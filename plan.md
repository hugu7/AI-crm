## Plan: AI CRM 原型系统（DeepSeek + Qwen 双 API 版）

**TL;DR** — 使用 Python + Streamlit 构建多页面 AI CRM 原型。文本任务由 DeepSeek API 驱动，图像 OCR 由阿里云百炼 Qwen 视觉模型驱动。API Key 均通过文件读取。分 4 阶段 19 步，阶段一~三已完成 ✅，阶段四待执行。

**API 配置**：

- `deepseek_api_key.txt` → DeepSeek API（文本/NLP），模型 `deepseek-v4-flash`，base_url `https://api.deepseek.com`
- `qwen_api_key.txt` → 阿里云百炼 Qwen API（图像 OCR），模型 `qwen-vl-max`，base_url `https://dashscope.aliyuncs.com/compatible-mode/v1`
- 两者均兼容 OpenAI SDK，Key 通过字节级过滤 + 正则提取，自动排除注释和中文

---

### 架构概览

```
CRM/
├── streamlit_app.py              # 主入口 + 首页导航
├── pages/
│   ├── 1_📊_dashboard.py         # 数据看板（KPI、图表）
│   ├── 2_👥_customers.py         # 客户列表 + 详情 + AI富化
│   ├── 3_📈_sales_funnel.py      # 销售漏斗 + 商机管理 + Lead Scoring
│   ├── 4_📋_contacts.py          # 联系人管理 + 活动时间轴
│   ├── 5_🎫_tickets.py           # 工单管理 + 智能路由
│   ├── 6_💬_ai_assistant.py      # AI助手（NLQ、知识库、会议纪要）
│   └── 7_⚙️_settings.py          # 演示控制面板（重置数据等）
├── src/
│   ├── __init__.py
│   ├── data/
│   │   ├── mock_data.py           # 所有模拟数据生成器
│   │   ├── sample_docs.py         # 示例名片/合同数据
│   │   └── knowledge_base.py      # 客服知识库
│   ├── ai/
│   │   ├── deepseek_client.py     # DeepSeek API 客户端（文本/NLP）
│   │   ├── qwen_client.py         # Qwen API 客户端（图像 OCR）🖼️
│   │   ├── ocr_nlp.py             # 名片/文档结构化提取 🤖🖼️
│   │   ├── activity_capture.py    # 沟通记录归档逻辑（本地模拟）
│   │   ├── enrichment.py          # 企业数据富化 🤖
│   │   ├── meeting_summary.py     # 会议纪要 + 待办生成 🤖
│   │   ├── lead_scoring.py        # 线索评分模型（规则引擎 + 🤖解释）
│   │   ├── nba.py                 # 下一步最佳行动推荐 🤖
│   │   ├── ticket_routing.py      # 工单意图识别 + 路由 🤖
│   │   ├── agent_assist.py        # 知识库搜索 + AI 回答 🤖
│   │   └── nlq.py                 # 自然语言查数据 🤖
│   ├── components/
│   │   ├── customer_card.py       # 客户信息卡片
│   │   ├── activity_timeline.py   # 活动时间轴
│   │   ├── score_badge.py         # 评分徽章
│   │   └── charts.py              # 可复用图表组件
│   └── utils/
│       ├── session.py             # session_state 初始化
│       └── demo_utils.py          # 演示辅助函数（动画、延迟等）
├── assets/
│   └── sample_files/              # 示例上传文件
├── .streamlit/
│   └── config.toml                # Streamlit 配置
├── deepseek_api_key.txt           # DeepSeek API Key（gitignore）
├── qwen_api_key.txt               # Qwen API Key（gitignore）
├── requirements.txt
└── README.md
```

🤖 = 使用 DeepSeek API 驱动　　🖼️ = 使用 Qwen 视觉 API 驱动

---

## 📋 分步执行清单（共 19 步，4 个阶段）

---

### 🔷 阶段一：项目骨架搭建（Step 1-3）

> **目标**：项目可启动、API 可调用、数据层就绪

---

#### **Step 1** — 项目初始化 + 依赖安装

创建所有空文件和目录结构：

- `requirements.txt`：`streamlit`, `pandas`, `plotly`, `openai`, `Pillow`, `faker`, `python-dateutil`
- `.streamlit/config.toml`：主题配色、wide 布局、页面标题 "AI CRM 原型"
- `streamlit_app.py`：主入口，`st.navigation()` 定义 7 个页面，首页显示欢迎信息
- `src/__init__.py` 及所有子包的 `__init__.py`
- `deepseek_api_key.txt`：存放 DeepSeek API Key（加入 `.gitignore`）

**验证**：`streamlit run streamlit_app.py` 启动成功，侧边栏显示 7 个页面入口

---

#### **Step 2** — DeepSeek API 客户端封装 ✅

`src/ai/deepseek_client.py`：

- 从 `deepseek_api_key.txt` 读取 API Key（字节级过滤 + 正则提取 `sk-` 模式，排除注释和中文）
- 封装 `OpenAI` 客户端（base_url=`https://api.deepseek.com`）
- `call_deepseek(prompt, system_prompt, model="deepseek-v4-flash")` → 返回文本
- `call_deepseek_json(prompt, system_prompt)` → 返回 parsed dict
- `check_api_status()` → API 连接状态检查

**验证**：✅ 首页状态面板显示"已连接"

---

#### **Step 3** — Mock 数据层 + Session 管理 ✅

`src/data/mock_data.py`：

- 固定随机种子 `seed(42)`，使用 Faker 生成中文数据
- `generate_customers(50)` — 50 家客户（名称、行业、规模、阶段、区域、创建日期）
- `generate_contacts(80)` — 80 个联系人（姓名、职位、电话、邮箱、所属客户）
- `generate_deals(30)` — 30 条商机（名称、金额、阶段、预计成交日、关联客户）
- `generate_tickets(20)` — 20 条工单（标题、内容、状态、优先级、关联客户）
- `generate_activities(50)` — 50 条活动（类型、摘要、日期、关联客户/商机）

`src/utils/session.py`：

- `init_session()` 函数：首次加载时初始化所有数据到 `st.session_state`
- 数据结构：`customers_df`, `contacts_df`, `deals_df`, `tickets_df`, `activities_df`
- 辅助函数：`get_customer_by_id()`, `get_contacts_for_customer()` 等

**验证**：在首页 `st.write(customers_df.head())` 能看到 50 条客户数据

---

### 🔷 阶段二：核心 CRM 页面（Step 4-7）

> **目标**：4 个 CRM 核心页面完整可用，可演示基本业务流程

---

#### **Step 4** — 数据看板页 ✅

`pages/1_📊_dashboard.py` + `src/components/charts.py`：

- 顶部 4 个 KPI 指标卡片：总客户数、本月新增、成单总额、整体转化率
- 销售漏斗柱状图（Plotly bar chart，按阶段汇总金额）
- 月度新增客户趋势折线图
- 客户行业分布饼图
- 最近 10 条活动动态列表
- 图表组件封装到 `src/components/charts.py`（`create_funnel_chart()`, `create_trend_chart()`, `create_pie_chart()`）

**验证**：看板页 4 个 KPI + 3 张图表 + 活动列表全部正确渲染

---

#### **Step 5** — 客户管理页 ✅

`pages/2_👥_customers.py` + `src/components/customer_card.py`：

- 客户列表表格：`st.dataframe` + 列配置（名称、行业、规模、评分、状态、区域）
- 搜索框 + 行业筛选下拉 + 状态筛选
- 点击行 → 展开客户详情面板：
  - 客户信息卡片（`customer_card.py`）
  - Tab 切换：基本信息 / 关联联系人 / 关联商机 / 活动时间轴
- 侧边栏新增客户表单（名称、行业、规模、区域、状态）
- 删除客户按钮（确认弹窗）

**验证**：完整 CRUD 流程 — 搜索筛选 → 查看详情 → 新增 → 删除

---

#### **Step 6** — 销售漏斗页 ✅

`pages/3_📈_sales_funnel.py`：

- 漏斗图：Plotly funnel chart（线索 → 初步接触 → 需求分析 → 报价 → 谈判 → 成交）
- 商机列表表格（名称、客户、金额、阶段、预计成交日、负责人）
- 阶段筛选下拉
- 点击商机行 → 展开商机详情：基本信息 + 关联客户 + 时间线
- 阶段推进按钮（模拟商机在各阶段流转）
- 新增商机表单（侧边栏）

**验证**：漏斗图反映商机分布，商机可在阶段间流转

---

#### **Step 7** — 联系人管理页 ✅

`pages/4_📋_contacts.py` + `src/components/activity_timeline.py`：

- 联系人列表表格（姓名、职位、公司、电话、邮箱）
- 搜索 + 公司筛选
- 联系人详情面板：基本信息 + 所属客户 + 沟通记录时间轴
- 活动时间轴组件（`activity_timeline.py`）：
  - 垂直时间轴，按日期倒序
  - 类型图标颜色：📧邮件=蓝、💬微信=绿、📅会议=橙、📞电话=紫
  - 支持类型筛选
- 模拟抓取按钮："📥 AI 抓取沟通记录" → 动画 → 新增活动
- 新增联系人表单

**验证**：联系人 CRUD + 时间轴正确展示 + 模拟抓取正常

---

### 🔷 阶段三：AI 功能集成（Step 8-16）

> **目标**：9 大 AI 功能全部接入 DeepSeek API，可真实演示智能能力
> 每个 Step 完成后即可独立演示该 AI 功能

---

#### **Step 8** — 🤖🖼️ 多格式文档智能提取 ✅

`src/ai/document_processor.py` + `src/ai/ocr_nlp.py` + `src/ai/qwen_client.py`：

- 格式自动检测：支持图片/PDF/Word/Excel/文本，自动路由到对应提取器
- 图片 OCR：Qwen 视觉模型 base64 传图 → 返回识别文本
- PDF 处理：PyMuPDF 渲染首页 → Qwen OCR（所有 PDF 统一走 OCR）
- Word 提取：python-docx 提取段落和表格文字
- Excel 解析：pandas + openpyxl 读取表格 → Markdown 格式化文本
- 文本读取：自动编码检测（UTF-8/GBK）后读取
- 结构化提取：原始文本 → DeepSeek API → JSON 字段（姓名、职位、电话、邮箱、公司、地址等）
- 降级方案：4 级分层降级，Qwen 不可用时图片/PDF 自动降级
- UI：客户管理页 Expander，左侧格式感知预览 / 右侧可编辑确认表单
- 预置 11 个示例（3 名片 + 2 合同 + 2 Word + 2 Excel + 2 PDF）

**验证**：✅ 上传各格式 → 自动检测 → 对应提取器 → DeepSeek 结构化 → 确认创建

---

#### **Step 9** — 🤖 企业数据自动富化 ✅

`src/ai/enrichment.py`：

- 在客户详情页添加"✨ AI 一键富化"按钮
- 将公司名称发送给 DeepSeek API，要求返回：
  - 公司全称、成立日期、注册资本、员工规模
  - 所属行业、主营业务
  - 融资情况（轮次、金额、投资方）
  - 高管团队（CEO、CTO、CFO 姓名）
  - 近期重要动态（2-3 条）
- 展示"富化前 vs 富化后"对比卡片
- 富化数据自动合并到客户档案中

**验证**：点击富化 → 加载动画 → 客户信息补全 → 对比卡片展示

---

#### **Step 10** — 🤖 会议纪要 + 待办事项生成 ✅

`src/ai/meeting_summary.py`：

- 在 AI 助手页（`6_💬_ai_assistant.py`）创建"会议纪要" Tab
- 输入区域：粘贴会议对话文本（或选择预置的 3 段示例）
- 调用 DeepSeek API，结构化输出：
  - 会议摘要（3-5 句）
  - 客户核心痛点（bullet list）
  - 竞品提及（如有）
  - 待办事项列表（任务描述、负责人、截止日期、优先级）
  - 整体情绪判断（👍积极 / 😐中性 / 👎消极）
- 待办事项支持一键"添加到任务列表"（存入 session_state）
- 预置示例：SaaS 产品销售会议、客户投诉处理会议、合同谈判会议

**验证**：选择示例 → 生成摘要 → 待办列表 → 添加任务成功

---

#### **Step 11** — 🤖 线索智能打分与排序 ✅

`src/ai/lead_scoring.py`：

- 评分引擎（规则 + AI 解释）：
  - 规则部分：职位权重 30%、公司规模 25%、行业匹配 20%、行为信号 25%
  - AI 部分：调用 DeepSeek 对商机生成一段"评分理由"说明
- 在销售漏斗页的商机列表中添加"AI 评分"列，显示分数徽章：
  - 🔥 85+ 红色 — "优先分配销冠"
  - 🔵 40-84 蓝色 — "常规跟进"
  - ⚪ <40 灰色 — "自动培育池"
- 点击分数 → 弹窗显示各维度得分明细 + AI 生成的评分理由
- 模拟自动分配：高分商机自动标记为"优先"

**验证**：商机列表显示分数徽章，点击查看评分明细 + AI 理由

---

#### **Step 12** — 🤖 下一步最佳行动推荐 NBA ✅

`src/ai/nba.py`：

- 生命周期判定：根据客户最后活动日期、订单状态、使用频率判断阶段
- 调用 DeepSeek API，传入客户档案 + 阶段 + 历史数据，生成推荐：
  - 推荐行动（具体可执行）
  - 推荐理由（基于数据分析）
  - 预计转化率/成功率（百分比）
  - 优先级（高/中/低）
  - 建议执行时间窗口
- 在客户详情页 + 首页看板展示 NBA 推荐卡片
- 每张卡片含"接受"和"忽略"按钮

**验证**：打开客户详情 → 看到个性化推荐卡片 → 内容合理

---

#### **Step 13** — 🤖 智能工单路由与意图识别 ✅

`src/ai/ticket_routing.py`：

- 新建工单/查看工单时，将内容发送给 DeepSeek API，要求返回：
  - 意图分类（产品故障 / 退款 / 咨询 / 投诉 / 账号问题）
  - 情绪判断（😡愤怒 / 😐平静 / 😊满意）
  - 紧急程度（紧急 / 普通 / 低）
  - 推荐分配理由
- 工单列表显示意图标签（带颜色）+ 情绪表情
- 自动路由模拟：显示推荐分配的客服 + 理由
- 创建 `pages/5_🎫_tickets.py` 工单管理页

**验证**：新建工单输入投诉内容 → 自动显示意图/情绪标签 → 推荐路由结果

---

#### **Step 14** — 🤖 客服知识库"智能外脑" ✅

`src/ai/agent_assist.py` + `src/data/knowledge_base.py`：

- 知识库预置 30+ 条 FAQ（产品使用、故障排除、退款政策、账号管理等）
- 工单详情页侧边栏：显示"🤖 AI 助手"面板
- 根据工单内容/客服输入的问题：
  - 先本地 TF-IDF 匹配 Top-5 相关 FAQ
  - 将 Top-5 + 客户问题发送给 DeepSeek，要求：
    - 选出最相关的 1-3 条
    - 生成综合回答建议
    - 推荐下一步操作
- 展示：最相关 FAQ 列表 + AI 综合建议

**验证**：输入客户问题 → 侧边栏显示相关 FAQ + AI 回答建议

---

#### **Step 15** — 🤖 自然语言查数据 NLQ ✅

`src/ai/nlq.py`：

- AI 助手页创建"💬 数据问答" Tab
- 聊天式界面（`st.chat_message` + `st.chat_input`）
- 用户输入自然语言问题 →
  1. 将问题 + 可用数据 Schema 描述发送给 DeepSeek
  2. AI 返回：要执行的查询逻辑（Python pandas 代码风格）+ 图表类型建议 + 一句话结论
  3. 系统执行查询逻辑，生成对应图表（Plotly）
  4. 展示图表 + AI 结论
- 预置 10 个示例问题快捷按钮（点击即问）
- 错误处理：无法解析时友好提示 + 建议可用问题

**验证**：输入"华东区上月新客数量" → 返回正确图表 + 结论

---

#### **Step 16** — 集成测试：AI 功能全流程串联 ✅

- 梳理并测试完整演示路径：
  - 路径 A 销售视角：看板 → 查看客户 → AI 富化 → 查看商机评分 → NBA 推荐
  - 路径 B 客服视角：新建工单 → 意图识别 → 知识库辅助 → 关闭工单
  - 路径 C 管理视角：看板 → NLQ 提问 → 查看报表
- 确保 session_state 在各页面间数据一致

**验证**：三条演示路径完整走通，无报错

---

### 🔷 阶段四：演示润色（Step 17-19）

> **目标**：UI 美化、演示流程顺畅、文档齐全

---

#### **Step 17** — 演示控制面板 + 首页美化

`pages/7_⚙️_settings.py`：

- 🔄 一键重置所有数据（重新生成 mock 数据）
- 🎭 预设演示场景切换（默认 / 大量客户 / 高压工单 / 季度末冲刺）
- ⏱️ AI 响应延迟调节滑块（让过渡动画更明显）
- 🔌 AI 功能开关（逐个开启/关闭各 AI 模块）

`streamlit_app.py` 首页改版：

- 产品名称 + Slogan + Logo（emoji/文字）
- 三大角色快速入口卡片（销售、客服、管理者）
- 系统状态概览

**验证**：设置页功能正常，首页美观

---

#### **Step 18** — UI 统一美化

- 全局 CSS 自定义：主色调 #1a73e8（Google Blue 风格）
- 卡片样式：圆角、阴影、hover 效果
- 按钮统一样式
- `st.toast` 成功/失败提示
- `st.spinner` AI 处理动画
- `st.balloons` 成交庆祝动画
- 所有页面标题和说明文案统一风格

**验证**：7 个页面视觉风格统一，动画流畅

---

#### **Step 19** — README + 最终验证

- `README.md`：项目介绍、功能列表、快速启动、演示指南、截图占位
- `requirements.txt` 最终确认 + 版本锁定
- `.gitignore`：排除 `deepseek_api_key.txt`、`__pycache__`、`.streamlit/secrets.toml`
- 全流程最终测试

**验证**：按 README 从零启动项目，完整演示无报错

---

## 📊 总结：19 步一览

| 阶段 | 步骤 | 内容                    | 🤖   |
| ---- | ---- | ----------------------- | ---- |
| 一   | 1    | 项目初始化 + 依赖       | ✅   |
| 一   | 2    | DeepSeek API 客户端     | ✅   |
| 一   | 3    | Mock 数据 + Session     | ✅   |
| 二   | 4    | 数据看板页              | ✅   |
| 二   | 5    | 客户管理页              | ✅   |
| 二   | 6    | 销售漏斗页              | ✅   |
| 二   | 7    | 联系人管理页            | ✅   |
| 三   | 8    | 多格式文档智能提取      | ✅🖼️ |
| 三   | 9    | 企业数据富化            | ✅   |
| 三   | 10   | 会议纪要 + 待办生成     | ✅   |
| 三   | 11   | 线索智能打分            | ✅   |
| 三   | 12   | 下一步最佳行动 NBA      | ✅   |
| 三   | 13   | 智能工单路由            | ✅   |
| 三   | 14   | 客服知识库外脑          | ✅   |
| 三   | 15   | 自然语言查数据 NLQ      | ✅   |
| 三   | 16   | AI 功能全流程串联       | ✅   |
| 四   | 17   | 演示控制面板 + 首页美化 | —    |
| 四   | 18   | UI 统一美化             | —    |
| 四   | 19   | README + 最终验证       | —    |

---

## 🔑 关键决策

| 决策             | 说明                                                                    |
| ---------------- | ----------------------------------------------------------------------- |
| **DeepSeek API** | 文本/NLP 任务，模型 `deepseek-v4-flash`，Key 文件读取，字节级过滤       |
| **Qwen API**     | 图像 OCR 任务，模型 `qwen-vl-max`，阿里云百炼 OpenAI 兼容端点           |
| **OCR 流水线**   | 图片 → Qwen 视觉 OCR → DeepSeek 结构化 JSON；Qwen 不可用时自动降级      |
| **API 使用范围** | 8 个 AI 模块调用真实 API（7 个 DeepSeek + 1 个 Qwen），活动捕获本地模拟 |
| **数据层**       | 全部 Mock 数据，`st.session_state` 管理，固定种子 `seed(42)` 确保可复现 |
| **UI 框架**      | 纯 Streamlit 原生组件，不引入额外前端                                   |
| **范围排除**     | 无用户认证、无数据库持久化、无真实邮件/微信对接                         |
