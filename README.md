# 🤖 AI CRM 原型系统

**智能客户关系管理系统 — 产品概念验证演示**

基于 Python + Streamlit 构建的多页面 AI CRM 原型，文本任务由 **DeepSeek API** 驱动，图像 OCR 由**阿里云百炼 Qwen 视觉模型**驱动。

---

## ✨ 核心功能

### 🏢 核心 CRM

| 页面          | 功能                                                   |
| ------------- | ------------------------------------------------------ |
| 📊 数据看板   | KPI 指标卡片、漏斗图、趋势图、饼图、区域分布、最近活动 |
| 👥 客户管理   | 客户列表 + 搜索筛选 + 详情面板 + CRUD                  |
| 📈 销售漏斗   | 漏斗图、商机列表、阶段推进、AI 线索评分                |
| 📋 联系人管理 | 联系人列表、沟通记录时间轴、AI 抓取                    |
| 🎫 工单管理   | 工单列表、智能路由（意图识别+情绪分析）                |

### 🤖 AI 智能能力（13 大模块）

| 模块              | 说明                                                | 引擎               |
| ----------------- | --------------------------------------------------- | ------------------ |
| 📇 名片 OCR 提取  | 上传名片图片 → Qwen 视觉 OCR → DeepSeek 结构化 JSON | Qwen + DeepSeek    |
| ✨ 企业数据富化   | 一键补全工商信息、融资、高管团队                    | DeepSeek           |
| 🎯 线索智能评分   | 规则引擎 + AI 评分理由生成                          | DeepSeek           |
| 🚀 最佳行动推荐   | 基于生命周期 + 历史数据推荐下一步行动               | DeepSeek           |
| 📧 AI 外呼草稿    | 6 种沟通场景 × 客户画像 → 个性化邮件/话术草稿       | DeepSeek           |
| 🌱 AI 培育策略    | 为潜在客户自动生成分阶段培育计划                    | DeepSeek           |
| 🔍 全域语义搜索   | 自然语言跨五表搜索，AI 意图理解 + 关键词回退        | DeepSeek           |
| 🏥 关系健康度     | 多轮会议追踪情绪走势、痛点演变、竞品动向            | DeepSeek           |
| 🎫 智能工单路由   | 意图分类 + 情绪判断 + 自动分配                      | DeepSeek           |
| 🧠 知识库外脑     | 关键词匹配 FAQ + AI 综合回答建议                    | DeepSeek           |
| 💬 自然语言查数据 | 用大白话提问，AI 生成图表和结论                     | DeepSeek           |
| 🎙️ 会议纪要生成   | 粘贴对话或上传录音 → AI 转录 + 摘要 + 痛点 + 待办   | DeepSeek + Whisper |
| 🎤 语音转文字     | 上传会议录音/视频，Whisper 自动转录为文字           | OpenAI Whisper     |

---

## 🚀 快速启动

### 1. 环境准备

```bash
# Python 3.10+ 推荐
pip install -r requirements.txt
```

### 2. 配置 API Key

创建 `deepseek_api_key.txt`（文本/NLP 任务）：

```
sk-your-deepseek-api-key
```

创建 `qwen_api_key.txt`（图像 OCR 任务）：

```
sk-your-qwen-api-key
```

> 两个文件均已加入 `.gitignore`，不会提交到版本控制。

### 3. 启动应用

```bash
streamlit run streamlit_app.py
```

浏览器访问 `http://localhost:8501` 即可。

---

## 🎭 演示场景

在「⚙️ 演示控制」页面可一键切换四种场景：

| 场景        | 数据规模                     | 适用演示     |
| ----------- | ---------------------------- | ------------ |
| 🏠 默认     | 50 客户 / 30 商机 / 20 工单  | 日常演示     |
| 🏢 大客户   | 100 客户 / 60 商机 / 40 工单 | 数据量展示   |
| 🚨 高压工单 | 50 工单（15 紧急）           | 客服压力测试 |
| 📊 季度冲刺 | 40 商机偏后期高金额          | 业绩冲刺演示 |

---

## 📁 项目结构

```
CRM/
├── streamlit_app.py              # 主入口 + 首页
├── pages/
│   ├── 1_📊_dashboard.py         # 数据看板
│   ├── 2_👥_customers.py         # 客户管理 + AI 富化
│   ├── 3_📈_sales_funnel.py      # 销售漏斗 + 评分
│   ├── 4_📋_contacts.py          # 联系人管理
│   ├── 5_🎫_tickets.py           # 工单管理 + 智能路由
│   ├── 6_💬_ai_assistant.py      # AI 助手（会议/NLQ/待办）
│   └── 7_⚙️_settings.py          # 演示控制面板
├── src/
│   ├── ai/                       # AI 模块
│   │   ├── deepseek_client.py    # DeepSeek API 客户端
│   │   ├── qwen_client.py        # Qwen 视觉 API 客户端
│   │   ├── ocr_nlp.py            # 名片/文档 OCR 流水线
│   │   ├── document_processor.py # 多格式文档智能提取
│   │   ├── enrichment.py         # 企业数据富化
│   │   ├── lead_scoring.py       # 线索评分
│   │   ├── nba.py                # 下一步最佳行动推荐
│   │   ├── outreach.py           # AI 外呼草稿生成 📧
│   │   ├── nurture.py            # AI 培育策略建议 🌱
│   │   ├── ticket_routing.py     # 智能工单路由
│   │   ├── agent_assist.py       # 知识库外脑
│   │   ├── nlq.py                # 自然语言查数据
│   │   ├── meeting_summary.py    # 会议纪要生成
│   │   ├── semantic_search.py    # 全域语义搜索
│   │   ├── relationship_health.py # 客户关系健康度
│   │   └── speech_to_text.py     # 语音转文字（Whisper）
│   ├── components/               # 可复用 UI 组件
│   │   ├── charts.py             # Plotly 图表组件
│   │   ├── customer_card.py      # 客户信息卡片
│   │   ├── activity_timeline.py  # 活动时间轴
│   │   ├── score_badge.py        # 评分徽章
│   │   └── global_search.py      # 全局搜索组件
│   ├── data/                     # 数据层
│   │   ├── mock_data.py          # Mock 数据生成器
│   │   ├── sample_docs.py        # 示例名片/合同数据
│   │   └── knowledge_base.py     # 客服知识库
│   └── utils/
│       ├── session.py            # Session 状态管理
│       └── ui.py                 # 全局 UI 样式
├── assets/sample_files/          # 示例上传文件
├── .streamlit/config.toml        # Streamlit 配置
├── requirements.txt
└── README.md
```

---

## 🔧 技术栈

| 类别     | 技术                               |
| -------- | ---------------------------------- |
| 框架     | Streamlit ≥1.32                    |
| 数据处理 | Pandas ≥2.0                        |
| 可视化   | Plotly ≥5.18                       |
| AI 文本  | DeepSeek API (`deepseek-v4-flash`) |
| AI 视觉  | 阿里云百炼 Qwen (`qwen-vl-max`)    |
| 语音识别 | OpenAI Whisper ≥20250625           |
| 数据模拟 | Faker ≥22.0                        |

---

## 🗺️ 演示路径

### 销售视角

看板 → 查看客户 → AI 富化 → AI 外呼草稿 → 商机评分 → NBA 推荐 → AI 培育策略

### 客服视角

新建工单 → 意图识别 → 知识库辅助 → 关闭工单

### 管理视角

看板 → NLQ 提问 → 查看报表 → AI 会议纪要

---

## ⚠️ 注意事项

- 本项目为**原型演示系统**，所有数据为模拟生成（固定种子 seed=42）
- 无用户认证、无数据库持久化、无真实邮件/微信对接
- API Key 通过本地文件读取，请确保文件置于项目根目录
- DeepSeek API 和 Qwen API 均兼容 OpenAI SDK 格式

---

## 📝 License

MIT — 仅供学习与演示使用。
