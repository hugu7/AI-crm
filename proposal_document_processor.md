# 📋 改动方案：多格式文档处理器

> 状态：**已决议，待执行** → 按批次顺序逐步实施
> 目标：将现有的"仅图片 OCR"扩展为"全格式客户信息智能提取"

---

## 一、当前状态分析

### 现有流水线

```
用户上传文件 → file_uploader(type=["jpg","jpeg","png","pdf","txt"])
    → 如果是图片：base64 → Qwen OCR → 原始文本
    → 如果不是图片：跳到降级（文件名推断）
    → DeepSeek 结构化提取 → JSON 表单
```

### 现有局限

| 问题         | 说明                                                             |
| ------------ | ---------------------------------------------------------------- |
| 不支持 Word  | `.docx` 无法上传                                                 |
| 不支持 Excel | `.xlsx/.csv` 无法上传                                            |
| PDF 处理缺失 | 虽在 accept type 中，但无专门处理逻辑（非图片 PDF 无法提取文字） |
| 格式不感知   | 所有文件走同一路径，无格式差异化处理                             |
| 降级太粗糙   | PDF/Word 等可提取文本的也降级到"文件名推断"                      |
| 大 PDF 风险  | 整本 PDF 直接 base64 给 Qwen 可能超 token 限制                   |

---

## 二、目标架构

```
文件上传
  │
  ├─ ① 格式检测（detect_format）
  │     ├── .jpg/.png/.bmp/.webp/.tiff → "image"
  │     ├── .pdf                          → "pdf"
  │     ├── .docx/.doc                    → "word"
  │     ├── .xlsx/.xls/.csv              → "excel"
  │     └── .txt/.md/.json               → "text"
  │
  ├─ ② 格式路由 → 对应提取器
  │     ├── image  → Pillow 验证 + Qwen OCR 识别文字
  │     ├── pdf    → PyMuPDF 渲染首页(200DPI) → Qwen OCR（统一走OCR）
  │     ├── word   → python-docx 提取段落文字
  │     ├── excel  → pandas 读取表格→格式化文本
  │     └── text   → 直接读取 UTF-8/GBK 原文
  │
  └─ ③ DeepSeek 结构化提取（统一出口）
        → 输入：提取到的原文 + 文件类型标记
        → 输出：结构化 JSON（姓名、职位、电话、邮箱、公司、地址、摘要…）
```

### 关键技术决策

| 决策           | 选项 A                                     | 选项 B                    | 推荐                                           |
| -------------- | ------------------------------------------ | ------------------------- | ---------------------------------------------- |
| PDF 文字提取库 | **PyMuPDF (fitz)** — 轻量、快、Apache 协议 | pdfplumber — 表格强但慢   | **PyMuPDF**（首选），pdfplumber 作为备选       |
| PDF 处理策略   | **统一转图片→Qwen OCR**                    | 先提取文字再判断          | 【决议2】统一走OCR，逻辑简洁，大PDF只处理前3页 |
| Word 提取      | **python-docx** — 轻量纯 Python            | docx2txt — 更简单但功能少 | **python-docx**                                |
| Excel 提取     | **openpyxl** + pandas                      | xlrd（仅 .xls）           | **开放选择**：pandas 自动识别引擎              |
| 大文件策略     | 截断前 8000 字符                           | 分页处理                  | **截断**：名片/合同信息通常在前几页            |

---

## 三、文件改动清单

### 3.1 新建文件

#### `src/ai/document_processor.py`（核心模块，约 250 行）

```
职责：多格式文档的统一处理入口

函数清单：
  detect_format(filename, mime_type) → "image"|"pdf"|"word"|"excel"|"text"
  extract_text_from_image(image_bytes, filename) → str      # P: Qwen OCR
  extract_text_from_pdf(pdf_bytes, filename) → str          # P: PyMuPDF渲染首页→Qwen OCR
  extract_text_from_word(docx_bytes, filename) → str        # P: python-docx
  extract_text_from_excel(file_bytes, filename) → str       # P: pandas → 表格文本化
  extract_text_from_text(file_bytes) → str                  # P: 编码检测+读取
  process_document(file_bytes, filename, mime_type) → dict  # 主入口
```

处理逻辑伪代码：

```python
def process_document(file_bytes, filename, mime_type=""):
    doc_type = detect_format(filename, mime_type)

    # 格式路由
    if doc_type == "image":
        raw_text = extract_text_from_image(file_bytes, filename)
    elif doc_type == "pdf":
        raw_text = extract_text_from_pdf(file_bytes, filename)
    elif doc_type == "word":
        raw_text = extract_text_from_word(file_bytes, filename)
    elif doc_type == "excel":
        raw_text = extract_text_from_excel(file_bytes, filename)
    elif doc_type == "text":
        raw_text = extract_text_from_text(file_bytes)
    else:
        raise ValueError(f"不支持的格式: {doc_type}")

    # 结构化提取（统一通过 DeepSeek）
    result = extract_from_raw_text(raw_text, filename, doc_type)
    result["提取方式"] = _describe_method(doc_type)
    return result
```

#### `src/data/sample_docs.py` — 追加示例数据

追加的示例类型：

| 名称                        | 类型  | 说明                       |
| --------------------------- | ----- | -------------------------- |
| `sample_word_client_info`   | Word  | 客户信息登记表（段落文本） |
| `sample_excel_contact_list` | Excel | 客户联系人列表（表格数据） |
| `sample_pdf_contract`       | PDF   | 合同/协议（多页文本）      |

### 3.2 修改文件

#### `src/ai/ocr_nlp.py` — 向后兼容重构

改动量：小（约 20 行改动）

- 保留现有 `extract_business_card()` 函数签名不变
- 内部改为调用 `document_processor.process_document()`
- 旧函数标记 deprecated 但继续可用

```python
# 新增向后兼容入口
def extract_business_card(file_description="", image_data=None, filename=""):
    """已弃用，请使用 document_processor.process_document()"""
    from src.ai.document_processor import process_document
    # 适配旧参数到新接口...
```

#### `pages/2_👥_customers.py` — UI 增强

改动量：中（约 60 行改动）

**上传组件改动：**

| 项目        | 旧值                               | 新值                                                                                  |
| ----------- | ---------------------------------- | ------------------------------------------------------------------------------------- |
| `type` 参数 | `["jpg","jpeg","png","pdf","txt"]` | `["jpg","jpeg","png","bmp","webp","tiff","pdf","docx","xlsx","xls","csv","txt","md"]` |
| help 文案   | "上传真实名片图片 → …"             | "支持图片/PDF/Word/Excel/文本，AI 自动识别格式并提取信息"                             |

**预览区改动：**

- 图片格式 → 保持现有 `st.image()` 预览
- PDF → 显示文件图标 + 页数
- Word/Excel → 显示文件图标 + 格式标签
- 文本 → 显示前 500 字符预览

**处理按钮改动：**

- 按钮文案从"🔍 AI 识别提取" → "🔍 AI 智能提取"（去掉 OCR 字样，因为是通用处理）
- spinner 文案动态显示：`f"🤖 检测到 {格式名}，正在提取…"`

**格式状态提示：**

- 上传后自动显示格式检测结果，如 `✅ 检测到 PDF 文档 — 将提取文字后 AI 结构化`

#### `requirements.txt` — 新增依赖

新增 3 个依赖（均为可选，缺失时优雅降级）：

```
PyMuPDF>=1.23.0       # PDF 渲染为图片（用于 OCR）
python-docx>=1.1.0    # Word .docx 段落与表格提取
openpyxl>=3.1.0       # Excel .xlsx 读取（pandas 后端）
```

> 【决议1】以上为必装依赖，`pip install` 即可。`pdfplumber` 仅作为极端情况备选。

### 3.3 不修改的文件

| 文件                        | 原因                                      |
| --------------------------- | ----------------------------------------- |
| `src/ai/qwen_client.py`     | 接口不变，`vision_chat()` 继续使用        |
| `src/ai/deepseek_client.py` | 接口不变，`call_deepseek_json()` 继续使用 |
| 其余 6 个页面               | 不受影响                                  |
| `src/utils/session.py`      | 不受影响                                  |
| `src/utils/ui.py`           | 不受影响                                  |

---

## 四、各格式处理详细流程

### 4.1 图片 (.jpg/.png/.bmp/.webp/.tiff)

```
图片字节 → Pillow 验证有效性
    → base64 编码
    → Qwen vision_chat("请识别图中所有文字…")
    → 返回原始文本
    → DeepSeek 结构化 JSON
```

**边界处理：**

- 图片过大（>20MB）→ 提示用户压缩后再上传
- Qwen API 不可用 → 降级为文件名描述 → DeepSeek 推断
- 损坏图片 → Pillow 验证失败 → 返回错误提示

### 4.2 PDF (.pdf)

> 【决议2】统一走 OCR 路径

```
PDF 字节 → PyMuPDF (fitz) 打开
    → 获取页数
    → 只处理前 3 页（名片/合同关键信息在前几页）
    → 每页渲染为 PNG 图片（200 DPI）
    → base64 编码
    → Qwen vision_chat("请识别这份 PDF 文档中的所有文字…")
    → 返回原始文本
    → DeepSeek 结构化 JSON
```

**边界处理：**

- PyMuPDF 未安装 → 降级 Level 2：尝试 pdfplumber → 都失败则降级 Level 3
- 加密 PDF → 返回 `{"错误信息": "不支持加密 PDF，请先解密后上传"}`
- 超过 20 页 → `st.info("PDF 共 {n} 页，仅处理前 3 页")`
- 渲染失败 → 降级 Level 3

### 4.3 Word (.docx)

```
docx 字节 → python-docx 加载
    → 遍历所有 paragraphs，拼接文字
    → 同时提取 tables 中的文字（如有）
    → 返回原始文本
    → DeepSeek 结构化 JSON
```

**边界处理：**

- .doc（旧格式）→ 提示".doc 格式暂不支持，请转为 .docx 后上传"
- python-docx 未安装 → 降级为文件名描述 + DeepSeek 推断
- 表格数据 → 按 "表头: 值" 格式逐行输出

### 4.4 Excel (.xlsx/.xls/.csv)

```
文件字节 → pandas.read_excel() / read_csv()
    → 遍历所有 sheet
    → 每个 sheet 转为 Markdown 表格文本
    → 拼接所有 sheet 文本
    → DeepSeek 结构化 JSON
```

**边界处理：**

- 多个 sheet → 分别标注 sheet 名称
- 空 sheet → 跳过
- 超过 500 行 → 只取前 200 行
- openpyxl 未安装 → 降级为文件名描述

### 4.5 纯文本 (.txt/.md/.json/.xml)

```
文件字节 → 编码检测（UTF-8 → GBK → Latin-1）
    → 读取全文（截断前 8000 字符）
    → DeepSeek 结构化 JSON
```

**边界处理：**

- 编码检测失败 → 尝试 UTF-8，乱码时提示用户
- 超大文本 (>100KB) → 截断前 8000 字符

---

## 五、错误处理与降级策略

### 分层降级

```
Level 1：理想路径
  格式库可用 + API 可用 → 全功能处理

Level 2：格式库缺失
  如 PyMuPDF 未安装 → 尝试备选库 → 提示安装

Level 3：API 不可用
  Qwen 不可用 → 跳过 OCR，直接用文件名+文件元信息
  DeepSeek 不可用 → 返回原始文本作为结果，提示用户

Level 4：完全降级
  返回文件名 + 文件大小 + 格式类型作为基本信息
```

### 错误信息规范

```python
# 结果 dict 中始终包含：
{
  "提取方式": "PyMuPDF → DeepSeek" 或 "Qwen OCR → DeepSeek" 或 "降级：文件名推断",
  "格式类型": "pdf" | "image" | "word" | "excel" | "text",
  "错误信息": "" | "PyMuPDF 未安装，使用 pdfplumber 替代" | "...",
  # 以及已有的姓名、职位、电话等字段
}
```

---

## 六、讨论议题（已决议 ✅）

### ✅ 议题 1：依赖策略 → 方案 A

**决议**：PyMuPDF、python-docx、openpyxl 加入 `requirements.txt` 为**必装依赖**。纯 Python 库，pip 安装无门槛，体积小。运行时不再做可选降级（Level 2 仅作为极端情况兜底）。

### ✅ 议题 2：PDF 处理策略 → 方案 B

**决议**：所有 PDF **统一先转图片再 Qwen OCR**。使用 PyMuPDF 渲染前 3 页为 PNG（200 DPI），然后走 Qwen OCR。逻辑统一，避免扫描件判断失误。大 PDF（>20页）只处理前 3 页。

### ✅ 议题 3：旧接口兼容 → 方案 A

**决议**：保留 `ocr_nlp.extract_business_card()` 函数签名不变，内部转发到 `document_processor.process_document()`，标记 deprecated。`pages/2_👥_customers.py` 中的调用暂不修改（向后兼容），后续可平滑迁移。

### ✅ 议题 4：结果字段扩展 → 采纳建议

**决议**：

- 基础字段（姓名/职位/电话/邮箱/公司/地址）保持不变
- `"文档类型"` 细分为：`"名片"|"合同"|"客户信息表"|"联系人列表"|"其他"`
- 新增 `"多人信息"` 列表字段（当 Excel 有多行联系人时）
- 新增 `"提取方式"` 字段（如 `"PyMuPDF→Qwen→DeepSeek"`）
- 新增 `"格式类型"` 字段（`"image"|"pdf"|"word"|"excel"|"text"`）

### ✅ 议题 5：客户页 UI → 方案 A

**决议**：简洁为主。

- 上传后显示格式标签（如 `✅ PDF · 3 页`）
- 按钮改为"🔍 AI 智能提取"
- spinner 动态显示格式名（如 `"🤖 正在渲染 PDF 并进行 OCR 识别…"`）
- 不展示分步骤过程

---

## 七、建议执行顺序

考虑到改动之间的依赖关系，建议分 3 个批次执行：

### 批次 1：核心模块 + 依赖（无 UI 影响）

1. 更新 `requirements.txt`（加 3 个依赖）
2. 新建 `src/ai/document_processor.py`（全功能）
3. 重构 `src/ai/ocr_nlp.py`（适配新接口，保持兼容）
4. 追加 `src/data/sample_docs.py` 示例数据

**验证**：`python -c "from src.ai.document_processor import process_document; print('OK')"`

### 批次 2：UI 适配

5. 修改 `pages/2_👥_customers.py` — 上传组件增强
6. 修改 `pages/2_👥_customers.py` — 预览区适配不同格式
7. 修改 `pages/2_👥_customers.py` — 处理按钮适配

**验证**：Streamlit 运行，上传不同格式文件测试

### 批次 3：文档更新

8. 更新 `USER_GUIDE.md` 第 5.5 节（名片 OCR → 文档智能提取）
9. 更新 `plan.md`（如有需要）

---

> 📝 请逐项讨论上述议题，我会根据你的决策调整方案细节，然后按照确定的顺序执行。
