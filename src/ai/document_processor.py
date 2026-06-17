"""
多格式文档处理器 — AI CRM 原型
支持图片、PDF、Word、Excel、纯文本的自动格式检测与结构化提取

流水线：
  文件上传 → detect_format() → 路由到对应提取器 → DeepSeek 结构化 → 统一结果
"""

import base64
import io
from pathlib import Path
from typing import Optional

# ── 支持的格式映射 ────────────────────────────────────

IMAGE_EXTENSIONS  = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff", ".tif", ".gif"}
PDF_EXTENSIONS    = {".pdf"}
WORD_EXTENSIONS   = {".docx", ".doc"}
EXCEL_EXTENSIONS  = {".xlsx", ".xls", ".xlsm", ".csv"}
TEXT_EXTENSIONS   = {".txt", ".md", ".json", ".xml", ".html", ".htm", ".log", ".rtf"}

# MIME 类型兜底映射
MIME_TYPE_MAP = {
    "image/jpeg": "image", "image/png": "image", "image/bmp": "image",
    "image/webp": "image", "image/tiff": "image", "image/gif": "image",
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "word",
    "application/msword": "word",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "excel",
    "application/vnd.ms-excel": "excel",
    "text/csv": "excel",
    "text/plain": "text", "text/markdown": "text",
    "application/json": "text", "text/xml": "text", "application/xml": "text",
}

# 格式显示名
FORMAT_LABELS = {
    "image": "图片", "pdf": "PDF 文档", "word": "Word 文档",
    "excel": "Excel 表格", "text": "文本文件", "unknown": "未知格式",
}


# ═══════════════════════════════════════════════════════
# ① 格式检测
# ═══════════════════════════════════════════════════════

def detect_format(filename: str, mime_type: str = "") -> str:
    """
    根据文件扩展名和 MIME 类型判断文档格式。

    Returns: "image" | "pdf" | "word" | "excel" | "text" | "unknown"
    """
    ext = Path(filename).suffix.lower()
    if ext in IMAGE_EXTENSIONS:  return "image"
    if ext in PDF_EXTENSIONS:    return "pdf"
    if ext in WORD_EXTENSIONS:   return "word"
    if ext in EXCEL_EXTENSIONS:  return "excel"
    if ext in TEXT_EXTENSIONS:   return "text"

    # MIME 兜底
    if mime_type:
        return MIME_TYPE_MAP.get(mime_type.lower(), "unknown")
    return "unknown"


def describe_format(doc_type: str) -> str:
    """返回格式的中文描述名"""
    return FORMAT_LABELS.get(doc_type, "未知格式")


# ═══════════════════════════════════════════════════════
# ② 各格式文字提取器
# ═══════════════════════════════════════════════════════

def extract_text_from_image(image_bytes: bytes, filename: str = "") -> str:
    """
    图片 → Pillow 验证 → base64 → Qwen OCR → 文本。

    Raises: ValueError（图片损坏）, RuntimeError（Qwen API 不可用）
    """
    from PIL import Image

    # 验证图片有效性
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.verify()
    except Exception as e:
        raise ValueError(f"图片文件无法打开或已损坏: {e}") from e

    # Qwen OCR
    from src.ai.qwen_client import vision_chat
    image_b64 = base64.b64encode(image_bytes).decode("ascii")

    prompt = f"""请仔细观察并识别这张图片中的所有文字内容。
如果是名片，请提取：姓名、职位、公司名称、电话、邮箱、地址。
如果是合同或文档，请提取所有关键条款和内容。
文件名：{filename}
请完整输出你能看到的所有文字信息。"""

    return vision_chat(image_b64, prompt)


def extract_text_from_pdf(pdf_bytes: bytes, filename: str = "") -> str:
    """
    PDF → PyMuPDF 渲染前 3 页为 PNG → Qwen OCR → 文本。

    【决议2】所有 PDF 统一走 OCR，避免扫描件判断失误。
    """
    import fitz  # PyMuPDF

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total_pages = len(doc)
    max_pages = min(total_pages, 3)

    # 渲染页面为图片
    images_base64 = []
    for i in range(max_pages):
        page = doc.load_page(i)
        pix = page.get_pixmap(dpi=200)
        img_bytes = pix.tobytes("png")
        images_base64.append(base64.b64encode(img_bytes).decode("ascii"))

    doc.close()

    # 构建 Qwen 多图请求
    from src.ai.qwen_client import vision_chat_multi

    prompt = f"""请识别这份 PDF 文档中的所有文字内容（共 {max_pages}/{total_pages} 页）。
如果是名片，提取：姓名、职位、公司名称、电话、邮箱、地址。
如果是合同，提取：甲方、乙方、金额、条款、有效期。
如果是客户信息表，提取所有字段。
文件名：{filename}"""

    return vision_chat_multi(images_base64, prompt)


def extract_text_from_word(docx_bytes: bytes, filename: str = "") -> str:
    """
    Word .docx → python-docx 提取段落和表格 → 拼接文本。
    """
    from docx import Document

    doc = Document(io.BytesIO(docx_bytes))
    parts = []

    # 提取段落
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    # 提取表格
    for ti, table in enumerate(doc.tables):
        parts.append(f"\n[表格 {ti + 1}]")
        for ri, row in enumerate(table.rows):
            cells = [cell.text.strip() for cell in row.cells]
            parts.append(" | ".join(cells))

    if not parts:
        return ""

    return _truncate("\n".join(parts), 8000)


def extract_text_from_excel(file_bytes: bytes, filename: str = "") -> str:
    """
    Excel/CSV → pandas 读取 → Markdown 表格文本 → 截断。
    支持多个 sheet，空 sheet 跳过，超过 500 行只取前 200 行。
    """
    import pandas as pd
    from pathlib import Path

    ext = Path(filename).suffix.lower() if filename else ".xlsx"

    parts = []
    try:
        if ext == ".csv":
            dfs = {"Sheet1": pd.read_csv(io.BytesIO(file_bytes), nrows=200)}
        else:
            xl = pd.ExcelFile(io.BytesIO(file_bytes), engine="openpyxl")
            dfs = {}
            for sheet in xl.sheet_names:
                df = pd.read_excel(xl, sheet_name=sheet, nrows=200)
                if not df.empty:
                    dfs[sheet] = df
            xl.close()

        for sheet_name, df in dfs.items():
            if df.empty:
                continue
            total_rows = len(df)
            parts.append(f"## Sheet: {sheet_name}（共 {total_rows} 行）\n")
            parts.append(df.to_markdown(index=False))
            parts.append("")

    except Exception as e:
        raise ValueError(f"Excel/CSV 解析失败: {e}") from e

    if not parts:
        return ""

    return _truncate("\n".join(parts), 8000)


def extract_text_from_text(file_bytes: bytes) -> str:
    """
    纯文本 → 编码检测（UTF-8 → GBK → Latin-1）→ 读取全文。
    """
    # 尝试编码
    for encoding in ["utf-8", "gbk", "latin-1"]:
        try:
            text = file_bytes.decode(encoding)
            return _truncate(text, 8000)
        except (UnicodeDecodeError, LookupError):
            continue

    # 全失败
    return file_bytes.decode("utf-8", errors="replace")


# ═══════════════════════════════════════════════════════
# ③ 结构化提取（DeepSeek）
# ═══════════════════════════════════════════════════════

OCR_SYSTEM_PROMPT = """你是一个专业的名片/文档信息提取 AI。根据原始文字，提取结构化信息。

请始终以 JSON 格式输出：
{
  "姓名": "提取的姓名",
  "职位": "职位/职称",
  "电话": "电话号码",
  "邮箱": "电子邮箱",
  "公司名称": "公司名称",
  "地址": "公司地址",
  "文档类型": "名片 或 合同 或 客户信息表 或 联系人列表 或 其他",
  "关键摘要": "文档关键内容摘要（50字以内）",
  "多人信息": [
    {"姓名": "", "职位": "", "电话": "", "邮箱": ""}
  ],
  "其他字段": {},
  "置信度": "高 或 中 或 低"
}

如果某个字段无法提取，设为空字符串 ""。
如果是 Excel 表格且包含多行联系人，使用 "多人信息" 列表。
如果是合同，在 "其他字段" 中补充 甲方、乙方、金额、有效期。
确保 JSON 合法。"""


def extract_from_raw_text(raw_text: str, filename: str = "", doc_type: str = "") -> dict:
    """
    将提取的原始文本通过 DeepSeek 转换为结构化 JSON。
    """
    from src.ai.deepseek_client import call_deepseek_json

    prompt = f"""请从以下文档提取文本中提取结构化信息。

文件名：{filename}
文档格式：{describe_format(doc_type)}
原始文本：
{raw_text}

请提取所有可见字段，无法确定的设为空字符串。"""

    result = call_deepseek_json(
        prompt=prompt,
        system_prompt=OCR_SYSTEM_PROMPT,
        temperature=0.1,
        max_tokens=2048,
    )

    # 确保核心字段存在
    for field in ["姓名", "职位", "电话", "邮箱", "公司名称", "地址",
                   "文档类型", "关键摘要", "多人信息", "其他字段", "置信度"]:
        result.setdefault(field, "")

    return result


# ═══════════════════════════════════════════════════════
# ④ 主入口
# ═══════════════════════════════════════════════════════

def process_document(
    file_bytes: bytes,
    filename: str = "",
    mime_type: str = "",
) -> dict:
    """
    多格式文档处理主入口。

    Args:
        file_bytes: 文件字节数据
        filename: 原始文件名（用于格式检测）
        mime_type: MIME 类型（可选，兜底用）

    Returns:
        结构化结果 dict，始终包含：
        - 姓名、职位、电话、邮箱、公司名称、地址
        - 文档类型、格式类型、提取方式、置信度、关键摘要
        - 多人信息（Excel多行时）
        - 错误信息（处理失败时）
    """
    doc_type = detect_format(filename, mime_type)
    raw_text = ""
    error_msg = ""
    method = ""

    # ── 格式路由 ──
    try:
        if doc_type == "image":
            raw_text = extract_text_from_image(file_bytes, filename)
            method = "Qwen OCR"
        elif doc_type == "pdf":
            raw_text = extract_text_from_pdf(file_bytes, filename)
            method = "PyMuPDF渲染 → Qwen OCR"
        elif doc_type == "word":
            raw_text = extract_text_from_word(file_bytes, filename)
            method = "python-docx"
        elif doc_type == "text":
            raw_text = extract_text_from_text(file_bytes)
            method = "文本直接读取"
        elif doc_type == "excel":
            raw_text = extract_text_from_excel(file_bytes, filename)
            method = "pandas（openpyxl）"
        else:
            return _fallback_result(filename, doc_type,
                                    f"不支持的格式: {describe_format(doc_type)}")
    except Exception as e:
        error_msg = str(e)[:200]
        # 如果文字提取失败，尝试降级
        if not raw_text:
            return _fallback_result(filename, doc_type, error_msg)

    # ── 空内容检查 ──
    if not raw_text or not raw_text.strip():
        return _fallback_result(filename, doc_type,
                                f"{describe_format(doc_type)} 中未检测到文字内容")

    # ── DeepSeek 结构化 ──
    try:
        result = extract_from_raw_text(raw_text, filename, doc_type)
    except Exception as e:
        # DeepSeek 不可用：返回原始文本
        result = {
            "姓名": "", "职位": "", "电话": "", "邮箱": "",
            "公司名称": "", "地址": "", "文档类型": "",
            "关键摘要": raw_text[:200], "多人信息": [], "其他字段": {},
            "置信度": "低",
        }
        error_msg = f"DeepSeek 结构化失败: {str(e)[:100]}"

    # ── 补充元信息 ──
    result["格式类型"] = doc_type
    result["提取方式"] = f"{method} → DeepSeek" if not error_msg else f"{method}（结构化降级）"
    if error_msg:
        result["错误信息"] = error_msg
    else:
        result.setdefault("错误信息", "")

    return result


# ═══════════════════════════════════════════════════════
# ⑤ 降级辅助
# ═══════════════════════════════════════════════════════

def _fallback_result(filename: str, doc_type: str, error_msg: str = "") -> dict:
    """全链路降级：返回基本文件信息"""
    return {
        "姓名": "", "职位": "", "电话": "", "邮箱": "",
        "公司名称": "", "地址": "",
        "文档类型": "",
        "关键摘要": f"文件: {filename or 'unknown'}（{describe_format(doc_type)}）",
        "多人信息": [],
        "其他字段": {},
        "置信度": "低",
        "格式类型": doc_type,
        "提取方式": f"降级：文件名推断",
        "错误信息": error_msg or f"{describe_format(doc_type)} 处理失败，请检查文件格式",
    }


def _truncate(text: str, max_chars: int = 8000) -> str:
    """截断文本到 max_chars 字符，超出部分加省略标记"""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n\n…（原文共 {len(text)} 字符，已截断前 {max_chars} 字符）"
