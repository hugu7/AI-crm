# AI CRM 原型系统 — Streamlit → 静态 HTML 前端改造规划

> **规划日期**: 2026-06-17  
> **当前状态**: 分析完成，待执行  
> **目标**: 将 Streamlit 多页面应用改造为「Python 后端 API + 静态 HTML/CSS/JS 前端」架构

---

## 一、现状分析

### 1.1 当前架构

```
┌─────────────────────────────────────────────────┐
│                  Streamlit App                   │
│  streamlit_app.py (入口) + pages/* (8个页面)     │
│  ┌───────────────────────────────────────────┐  │
│  │  src/ai/          (13个AI模块)            │  │
│  │  src/components/  (UI组件)                │  │
│  │  src/data/        (mock数据+知识库)        │  │
│  │  src/utils/       (session+UI工具)         │  │
│  └───────────────────────────────────────────┘  │
│         ↓ 直接调用 (同步/进程内)                  │
│  ┌──────────────┐  ┌──────────────┐             │
│  │ DeepSeek API │  │  Qwen API    │             │
│  └──────────────┘  └──────────────┘             │
└─────────────────────────────────────────────────┘
```

### 1.2 核心问题

| 问题 | 说明 |
|------|------|
| **紧耦合** | 前端 UI（Streamlit）与业务逻辑/AI 调用混合在同一进程 |
| **状态管理** | 完全依赖 `st.session_state`，无法跨会话/跨用户共享 |
| **无 API 层** | 外部系统无法调用 CRM 功能 |
| **部署受限** | Streamlit 适合原型演示，不适合生产级多用户场景 |
| **UI 灵活性低** | Streamlit 的组件布局受限，无法精细控制交互 |

### 1.3 数据全景

| 数据实体 | DataFrame | 字段数 | 关键字段 |
|---------|-----------|--------|---------|
| 客户 | `customers_df` | ~12 | 客户ID, 公司名称, 行业, 区域, 状态, 员工规模 |
| 联系人 | `contacts_df` | ~10 | 联系人ID, 姓名, 职位, 所属客户ID, 是否决策人 |
| 商机 | `deals_df` | ~10 | 商机ID, 关联客户ID, 金额, 阶段, 成交概率 |
| 工单 | `tickets_df` | ~10 | 工单ID, 内容, 关联客户ID, 状态, 优先级 |
| 活动 | `activities_df` | ~8 | 活动ID, 类型, 关联客户ID, 执行人, 日期 |
| 待办 | `todo_list` (list) | — | 内存列表，非持久化 |
| 会议 | `meeting_history` (list) | — | 内存列表，非持久化 |

---

## 二、目标架构

### 2.1 新架构图

```
┌──────────────────────────────────────────────────────────┐
│                    静态前端 (Frontend)                     │
│              纯 HTML + CSS + JavaScript                    │
│  ┌────────────────────────────────────────────────────┐  │
│  │  可选框架: Vanilla JS / Alpine.js / htmx / Vue.js  │  │
│  │  图表库:   Chart.js / ECharts / Plotly.js          │  │
│  │  UI库:     Tailwind CSS / Bootstrap 5               │  │
│  └────────────────────────────────────────────────────┘  │
│                          │                                │
│                    REST API (JSON)                        │
│                          │                                │
├──────────────────────────┼────────────────────────────────┤
│                    后端服务 (Backend)                      │
│               Python FastAPI / Flask                       │
│  ┌────────────────────────────────────────────────────┐  │
│  │  api/                                               │  │
│  │    customers.py    ← CRUD + 富化 + OCR             │  │
│  │    deals.py        ← CRUD + 评分 + 推进            │  │
│  │    contacts.py     ← CRUD + 时间轴                 │  │
│  │    tickets.py      ← CRUD + 智能路由               │  │
│  │    dashboard.py    ← KPI + 图表数据                 │  │
│  │    ai.py           ← NLQ / 会议 / 搜索 / 培育等     │  │
│  │    settings.py     ← 场景切换 / 重置                 │  │
│  └────────────────────────────────────────────────────┘  │
│  ┌────────────────────────────────────────────────────┐  │
│  │  src/ (保留现有模块，作为后端服务层调用)             │  │
│  │    ai/  components/data/  utils/                     │  │
│  └────────────────────────────────────────────────────┘  │
│         ↓                                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ DeepSeek API │  │  Qwen API    │  │ Whisper      │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└──────────────────────────────────────────────────────────┘
```

### 2.2 技术选型建议

| 层次 | 推荐方案 | 备选方案 | 理由 |
|------|---------|---------|------|
| **后端框架** | **FastAPI** | Flask | 自动生成 OpenAPI 文档、类型校验、异步支持、文件上传友好 |
| **前端框架** | **Vanilla JS + htmx** | Vue.js / Alpine.js | 项目规模适中，htmx 可用 HTML 属性实现 AJAX，学习成本最低 |
| **CSS 框架** | **Tailwind CSS** | Bootstrap 5 | 原子化 CSS，现有项目的设计变量可直接映射为 Tailwind 配置 |
| **图表库** | **Chart.js + ECharts** | Plotly.js | 轻量、中文友好（ECharts）、支持漏斗图/仪表盘等 CRM 专属图表 |
| **数据存储** | **SQLite** | JSON 文件 | 单文件数据库，支持 SQL 查询，pandas 可直接读写 |
| **前端路由** | **Hash-based SPA** | 多页 HTML | 简单 SPA 用 `#/page` 路由，每个页面一个 HTML 片段 |

---

## 三、页面改造清单（共 8 页 → 8 个 HTML 视图）

### 3.1 首页 — `0_🏠_home.py` → `index.html`

| Streamlit 组件 | HTML 替代方案 |
|---------------|-------------|
| `st.markdown()` 标题/Hero | `<section>` + CSS 渐变背景 |
| `st.columns(3)` 角色卡片 | CSS Grid `grid-template-columns: repeat(3, 1fr)` |
| `st.button()` 导航按钮 | `<a>` 超链接 |
| `st.metric()` 统计数字 | 自定义 `.stat-card` 组件 |
| API 状态指示器 | `fetch('/api/status')` 轮询 |
| 功能速览网格 | CSS Grid 卡片 |

**API 依赖**: `GET /api/status`, `GET /api/stats/summary`

---

### 3.2 数据看板 — `1_📊_dashboard.py` → `dashboard.html`

| Streamlit 组件 | HTML 替代方案 |
|---------------|-------------|
| `st.metric()` ×4 KPI 卡片 | 自定义 `.kpi-card` 组件 |
| `st.plotly_chart()` 漏斗图 | Chart.js Bar + Line 双轴图 |
| `st.plotly_chart()` 趋势图 | Chart.js Line Chart |
| `st.plotly_chart()` 饼图 | Chart.js Doughnut Chart |
| `st.plotly_chart()` 区域分布 | Chart.js Horizontal Bar |
| `st.plotly_chart()` 仪表盘 | 自定义 SVG Gauge 组件 |
| 最近活动列表 | `<ul>` + `fetch` 动态渲染 |
| 阶段分布列表 | `<ul>` 动态渲染 |

**API 依赖**: `GET /api/dashboard/kpi`, `GET /api/dashboard/charts`, `GET /api/dashboard/activities/recent`

---

### 3.3 客户管理 — `2_👥_customers.py` → `customers.html`

| Streamlit 组件 | HTML 替代方案 |
|---------------|-------------|
| `st.text_input()` 搜索框 | `<input type="search">` + 防抖 |
| `st.selectbox()` 筛选 | `<select>` 下拉 + `onchange` |
| `st.radio()` 客户列表 | 左侧 `<ul>` 列表 + 点击高亮 |
| `st.dataframe()` 数据表 | 可选: Tabulator.js / 原生 `<table>` |
| 客户详情面板 | 右侧 `<div>` 动态渲染 |
| `st.tabs()` (联系人/商机/活动) | Tab 切换 (CSS `:target` 或 JS) |
| `st.expander()` 名片OCR | `<details>` 折叠面板 + 拖拽上传区 |
| `st.file_uploader()` | `<input type="file">` + Drag & Drop |
| `st.form()` 确认创建 | `<form>` + AJAX POST |
| `st.sidebar` 新增客户 | 侧边抽屉 `<aside>` 或模态框 |
| AI 富化按钮 | `<button>` + `fetch('/api/customers/{id}/enrich')` |
| NBA 行动推荐 | 卡片组件 + `fetch('/api/customers/{id}/nba')` |
| 外呼草稿 / 培育策略 | 按钮触发 + 结果渲染区 |
| 全局搜索导航消费 | `URLSearchParams` 读取 `?highlight=xxx` |

**API 依赖**: `GET/POST/PUT/DELETE /api/customers`, `POST /api/customers/{id}/enrich`, `POST /api/customers/{id}/nba`, `POST /api/customers/{id}/outreach`, `POST /api/customers/{id}/nurture`, `POST /api/documents/extract`

---

### 3.4 销售漏斗 — `3_📈_sales_funnel.py` → `funnel.html`

| Streamlit 组件 | HTML 替代方案 |
|---------------|-------------|
| `st.plotly_chart()` 漏斗图 | Chart.js 自定义漏斗 (或 ECharts Funnel) |
| `st.dataframe()` 商机列表 | `<table>` + 进度条 CSS |
| 阶段推进按钮组 | 水平按钮组 + 当前阶段高亮 |
| AI 评分按钮 + 结果 | `<button>` + 评分徽章组件 + 细分详情卡片 |
| `st.sidebar` 新增商机 | 侧边抽屉或模态框表单 |

**API 依赖**: `GET/POST/PUT /api/deals`, `POST /api/deals/score`, `PUT /api/deals/{id}/stage`

---

### 3.5 联系人管理 — `4_📋_contacts.py` → `contacts.html`

| Streamlit 组件 | HTML 替代方案 |
|---------------|-------------|
| 搜索 + 公司筛选 | 搜索框 + 下拉 |
| `st.radio()` 联系人列表 | 左侧列表 + 点击切换 |
| 详情面板 | 右侧卡片: 基本信息 + 决策人徽章 |
| 活动时间轴 | 自定义垂直时间轴 CSS |
| `st.multiselect()` 活动筛选 | 多选标签 |
| AI 抓取按钮 | `<button>` + Loading 状态 |
| `st.sidebar` 新增联系人 | 抽屉/模态框表单 |

**API 依赖**: `GET/POST /api/contacts`, `GET /api/activities?customer_id=xxx`, `POST /api/activities/capture`

---

### 3.6 工单管理 — `5_🎫_tickets.py` → `tickets.html`

| Streamlit 组件 | HTML 替代方案 |
|---------------|-------------|
| 工单列表 + 状态/优先级 | 表格 + 颜色标签 |
| AI 分析按钮 | 逐行 `<button>` + 内联展开详情 |
| 意图/情绪标签 | 彩色 `<span>` 徽章 |
| `st.expander()` 分析详情 | 折叠面板 (CSS transition) |
| 知识库外脑搜索 | `<input>` + 实时搜索建议 |
| `st.sidebar` 新建工单 | 抽屉/模态框表单 |

**API 依赖**: `GET/POST /api/tickets`, `POST /api/tickets/{id}/analyze`, `GET /api/knowledge-base/search?q=xxx`

---

### 3.7 AI 智能助手 — `6_💬_ai_assistant.py` → `ai_assistant.html`

| Streamlit 组件 | HTML 替代方案 |
|---------------|-------------|
| `st.tabs()` 4个标签页 | CSS Tab 组件 |
| **Tab 1: 会议纪要** | |
| 客户关联下拉 + 日期选择 | `<select>` + `<input type="date">` |
| `st.radio()` 输入方式 | 3个 radio 按钮切换面板 |
| `st.file_uploader()` 音频 | 拖拽上传区 + 进度条 |
| 语音转文字按钮 + 结果 | `<button>` + Loading + 可编辑 `<textarea>` |
| AI 分析 + 结果展示 | 分析结果卡片: 情绪/摘要/痛点/竞品/待办 |
| **Tab 2: 数据问答 (NLQ)** | |
| 自然语言输入 + 查询 | 搜索框 + `<button>` |
| 结果: 图表 + 结论 | Chart.js 动态渲染 + 文字结论 |
| **Tab 3: 待办清单** | |
| 待办列表 + 完成/删除 | 可交互 `<ul>` + checkbox |
| **Tab 4: 客户关系健康度** | |
| 客户选择 + 分析按钮 | `<select>` + `<button>` |
| 健康度仪表盘 + 评分 | SVG Gauge + 评分卡片 |

**API 依赖**: `POST /api/ai/meeting-summary`, `POST /api/ai/speech-to-text`, `POST /api/ai/nlq`, `GET/POST/PUT /api/todos`, `GET /api/ai/relationship-health/{customer_id}`

---

### 3.8 演示控制 — `7_⚙️_settings.py` → `settings.html`

| Streamlit 组件 | HTML 替代方案 |
|---------------|-------------|
| 数据重置按钮 | `<button>` + 确认对话框 |
| 数据统计指标 | `.stat-card` 组件 |
| 场景切换卡片 ×4 | CSS Grid 卡片 + 当前高亮 |
| 数据概览面板 | 3列布局: 客户状态/商机阶段/工单概览 |
| AI 模块开关 | Toggle Switch CSS |
| AI 延迟调节 | `<input type="range">` 滑块 |

**API 依赖**: `POST /api/settings/reset`, `POST /api/settings/scenario`, `GET/PUT /api/settings/ai-config`

---

## 四、API 接口设计（共约 30+ 个端点）

### 4.1 核心 CRUD API

```
# ── 客户 ──
GET    /api/customers                    # 列表（支持 ?search=&industry=&region=&status=）
GET    /api/customers/{id}               # 详情
POST   /api/customers                    # 新增
PUT    /api/customers/{id}               # 更新
DELETE /api/customers/{id}               # 删除

# ── 联系人 ──
GET    /api/contacts                     # 列表（支持 ?search=&customer_id=）
GET    /api/contacts/{id}                # 详情
POST   /api/contacts                     # 新增

# ── 商机 ──
GET    /api/deals                        # 列表（支持 ?stage=&owner=）
GET    /api/deals/{id}                   # 详情
POST   /api/deals                        # 新增
PUT    /api/deals/{id}/stage             # 阶段推进

# ── 工单 ──
GET    /api/tickets                      # 列表（支持 ?status=&priority=）
POST   /api/tickets                      # 新增

# ── 活动 ──
GET    /api/activities                   # 列表（支持 ?customer_id=&type=）
```

### 4.2 AI 功能 API

```
# ── 文档提取 ──
POST   /api/documents/extract            # 上传文件 → AI 提取结构化信息

# ── 企业富化 ──
POST   /api/customers/{id}/enrich        # AI 补全企业信息

# ── 线索评分 ──
POST   /api/deals/score                  # 批量评分（Body: deal_ids[]）
GET    /api/deals/{id}/score             # 单条评分

# ── 最佳行动推荐 ──
GET    /api/customers/{id}/nba           # NBA 行动推荐

# ── AI 外呼草稿 ──
POST   /api/customers/{id}/outreach      # 生成外呼草稿（Body: outreach_type）

# ── AI 培育策略 ──
POST   /api/customers/{id}/nurture       # 生成培育策略

# ── 全域语义搜索 ──
GET    /api/search?q=xxx                 # 自然语言搜索

# ── 智能工单路由 ──
POST   /api/tickets/{id}/analyze         # 意图分类+情绪分析+路由推荐

# ── 知识库外脑 ──
GET    /api/knowledge-base/search?q=xxx  # 搜索 FAQ

# ── 会议纪要 ──
POST   /api/ai/meeting-summary           # AI 分析会议（Body: text）
POST   /api/ai/speech-to-text            # 语音转文字（Body: audio_file）
GET    /api/meetings                     # 会议历史

# ── 自然语言查数据 ──
POST   /api/ai/nlq                       # NLQ 查询（Body: query）

# ── 关系健康度 ──
GET    /api/ai/relationship-health/{customer_id}  # 客户健康度分析

# ── 活动抓取 ──
POST   /api/activities/capture           # AI 抓取沟通记录
```

### 4.3 看板 & 系统 API

```
# ── 看板 ──
GET    /api/dashboard/kpi                # KPI 指标
GET    /api/dashboard/charts             # 图表数据（漏斗/趋势/饼图/区域）
GET    /api/dashboard/activities/recent  # 最近活动

# ── 系统 ──
GET    /api/status                       # API 连接状态
GET    /api/stats/summary                # 数据统计摘要
POST   /api/settings/reset               # 重置数据
POST   /api/settings/scenario            # 切换场景（Body: scenario）
GET    /api/settings/ai-config           # AI 配置
PUT    /api/settings/ai-config            # 更新 AI 配置
```

---

## 五、前端页面结构

### 5.1 文件组织

```
CRM提交/
├── backend/                        # 新增后端目录
│   ├── main.py                     # FastAPI 入口
│   ├── api/                        # API 路由
│   │   ├── __init__.py
│   │   ├── customers.py
│   │   ├── contacts.py
│   │   ├── deals.py
│   │   ├── tickets.py
│   │   ├── dashboard.py
│   │   ├── ai.py
│   │   └── settings.py
│   ├── models/                     # Pydantic 请求/响应模型
│   │   └── schemas.py
│   └── database.py                 # SQLite 初始化和连接
│
├── frontend/                       # 新增前端目录
│   ├── index.html                  # 首页（SPA 入口）
│   ├── pages/
│   │   ├── dashboard.html          # 数据看板
│   │   ├── customers.html          # 客户管理
│   │   ├── contacts.html           # 联系人管理
│   │   ├── funnel.html             # 销售漏斗
│   │   ├── tickets.html            # 工单管理
│   │   ├── ai_assistant.html       # AI 助手
│   │   └── settings.html           # 演示控制
│   ├── css/
│   │   ├── main.css                # 全局样式（迁移自 ui.py 的 CSS）
│   │   ├── components.css          # 组件样式（卡片/徽章/时间轴）
│   │   └── themes.css              # 颜色变量（从 charts.py + ui.py 提取）
│   ├── js/
│   │   ├── app.js                  # SPA 路由 + 全局状态管理
│   │   ├── api.js                  # API 请求封装 (fetch wrapper)
│   │   ├── components/
│   │   │   ├── charts.js           # 图表渲染（Chart.js/ECharts）
│   │   │   ├── search.js           # 全局搜索组件
│   │   │   ├── score-badge.js      # 线索评分徽章
│   │   │   ├── timeline.js         # 活动时间轴
│   │   │   └── upload.js           # 文件上传 + 拖拽
│   │   └── pages/
│   │       ├── dashboard.js        # 看板页面逻辑
│   │       ├── customers.js        # 客户页面逻辑
│   │       ├── contacts.js         # 联系人页面逻辑
│   │       ├── funnel.js           # 漏斗页面逻辑
│   │       ├── tickets.js          # 工单页面逻辑
│   │       ├── ai-assistant.js     # AI助手页面逻辑
│   │       └── settings.js         # 设置页面逻辑
│   └── assets/
│       └── images/                 # 图标/插图
│
├── src/                            # 保留现有后端代码
├── streamlit_app.py                # 保留（可选兼容）
├── pages/                          # 保留（可选兼容）
└── requirements.txt                # 更新，增加 FastAPI/uvicorn
```

### 5.2 SPA 路由设计 (Hash-based)

```
#/                  → 首页 (index.html 默认视图)
#/dashboard         → 数据看板
#/customers         → 客户管理
#/customers/{id}    → 客户详情
#/funnel            → 销售漏斗
#/contacts          → 联系人管理
#/tickets           → 工单管理
#/ai-assistant      → AI 智能助手
#/settings          → 演示控制
```

### 5.3 全局状态管理 (替代 st.session_state)

```javascript
// js/app.js — 简易全局状态
const AppState = {
    // 当前视图
    currentPage: 'home',
    
    // 数据缓存（替代 DataFrame session_state）
    customers: [],
    contacts: [],
    deals: [],
    tickets: [],
    activities: [],
    
    // 用户操作状态
    selectedCustomerId: null,
    selectedDealId: null,
    todoList: [],
    aiConfig: {},
    
    // 搜索导航
    navigateTo: null,
    
    // API 状态
    apiStatus: { deepseek: false, qwen: false },
    
    // 方法
    async loadCustomers(params) { ... },
    async loadDeals(params) { ... },
    // ...
};
```

---

## 六、核心改造难点与解决方案

### 6.1 图表迁移

| 当前 (Plotly) | 目标 (Chart.js / ECharts) | 难度 |
|-------------|--------------------------|------|
| `create_funnel_chart()` — 漏斗柱状+折线双轴 | ECharts Funnel + Bar 组合 / Chart.js 混合图 | ⭐⭐ |
| `create_trend_chart()` — 时间趋势线 | Chart.js Line Chart | ⭐ |
| `create_pie_chart()` — 饼图 | Chart.js Doughnut | ⭐ |
| `create_region_chart()` — 水平柱状图 | Chart.js Horizontal Bar | ⭐ |
| `create_conversion_gauge()` — 仪表盘 | 自定义 SVG Gauge / ECharts Gauge | ⭐⭐ |
| NLQ 动态生成图表 | 根据 `chart_type` 动态选择图表类型 | ⭐⭐⭐ |

### 6.2 数据表格

| 当前 (st.dataframe) | 目标方案 |
|-------------------|---------|
| 可排序、格式化列 | Tabulator.js (推荐) 或 DataTables.js |
| 进度条列 (成交概率) | Tabulator 自定义 formatter |
| 金额格式化 (¥) | Tabulator 自定义 formatter |

### 6.3 文件上传 + 文档处理

| 当前 | 目标 |
|------|------|
| `st.file_uploader()` | `<input type="file">` + Drag & Drop + 预览 |
| `st.spinner()` | 自定义 Loading 组件 + 进度条 (XMLHttpRequest.upload.onprogress) |
| OCR 结果表单 | 动态表单，从 API 响应填充 |

### 6.4 实时交互 (替代 st.rerun())

- Streamlit 中 `st.rerun()` 重新渲染整个页面
- 在新架构中：AJAX 请求 → 更新 DOM 局部 → 无需整页刷新
- 优势：**更流畅的用户体验**

### 6.5 轮询/实时更新

- 看板数据：`setInterval()` 定时拉取 KPI (30s/60s)
- API 状态：`setInterval()` 心跳检测 (10s)
- AI 任务：轮询状态或使用 Server-Sent Events (SSE)

---

## 七、分阶段执行计划

### Phase 1: 后端 API 搭建 (预计 3-4 天)

| 任务 | 说明 |
|------|------|
| 1.1 搭建 FastAPI 项目骨架 | `main.py`, CORS 配置, 静态文件服务 |
| 1.2 数据层改造 | 将 pandas DataFrame 操作封装为数据访问层 (SQLite) |
| 1.3 核心 CRUD API | customers/deals/contacts/tickets 增删改查 |
| 1.4 看板数据 API | KPI 计算、图表数据聚合接口 |
| 1.5 AI 功能 API | 封装现有 `src/ai/*` 模块为 API 端点 |
| 1.6 文件上传 API | 文档提取 (OCR)、语音转文字端点 |
| 1.7 系统 API | 状态检测、场景切换、数据重置 |

### Phase 2: 前端基础框架 (预计 2-3 天)

| 任务 | 说明 |
|------|------|
| 2.1 HTML 骨架 + SPA 路由 | index.html + Hash 路由 + 页面切换 |
| 2.2 CSS 设计系统 | 从 `ui.py` 提取 CSS 变量 → Tailwind 配置或原生 CSS |
| 2.3 全局布局组件 | 侧边栏导航 + 顶部栏 + 全局搜索框 |
| 2.4 API 请求层 | fetch 封装 + 错误处理 + Loading 状态 |
| 2.5 图表组件库 | 迁移现有 5 个图表为 Chart.js/ECharts |

### Phase 3: 页面逐个迁移 (预计 4-5 天)

| 任务 | 说明 |
|------|------|
| 3.1 首页 | Hero + 角色卡片 + 功能速览 |
| 3.2 数据看板 | KPI 卡片 + 4 图表 + 最近活动 |
| 3.3 客户管理 | 列表+详情+OCR上传+AI富化+NBA/外呼/培育 |
| 3.4 销售漏斗 | 漏斗图+商机列表+评分+阶段推进 |
| 3.5 联系人管理 | 列表+详情+时间轴+活动抓取 |
| 3.6 工单管理 | 列表+AI路由+知识库 |
| 3.7 AI 助手 | 4个Tab: 会议/NLQ/待办/健康度 |
| 3.8 演示控制 | 场景切换+重置+AI配置 |

### Phase 4: 联调与优化 (预计 1-2 天)

| 任务 | 说明 |
|------|------|
| 4.1 全流程联调 | 前后端数据流完整测试 |
| 4.2 响应式适配 | 移动端/平板适配 |
| 4.3 性能优化 | 图表懒加载、API 缓存、防抖搜索 |
| 4.4 文档更新 | 更新 README + USER_GUIDE |

---

## 八、技术决策待确认

| # | 决策点 | 选项 | 建议 |
|---|--------|------|------|
| 1 | 前端框架 | A) 纯 Vanilla JS  B) Vue.js  C) Alpine.js + htmx | **A (推荐)**: 项目以表单和图表为主，无需重型框架 |
| 2 | 图表库 | A) Chart.js  B) ECharts  C) Plotly.js | **B (推荐)**: 中文支持好，内置漏斗图/仪表盘 |
| 3 | CSS 框架 | A) Tailwind CSS  B) Bootstrap 5  C) 纯 CSS | **A (推荐)**: 与现有设计 token 无缝映射 |
| 4 | 数据表格 | A) Tabulator  B) DataTables  C) 原生 table | **A (推荐)**: 支持树形/进度条/格式化，无需 jQuery |
| 5 | 数据存储 | A) SQLite  B) 保持 pandas+JSON  C) PostgreSQL | **A (推荐)**: 单文件、零配置、pandas 原生读写 |
| 6 | SPA vs MPA | A) 单页应用 (SPA)  B) 多页应用 | **A (推荐)**: 共享导航栏，避免重复加载，体验接近原 Streamlit |
| 7 | 后端部署 | A) uvicorn 直接运行  B) Docker  C) Nginx+uWSGI | **A (推荐)**: 保持与 `streamlit run` 类似的简单启动方式 |

---

## 九、风险与注意事项

1. **数据一致性**: Streamlit 当前所有数据在内存 (st.session_state)，改为 SQLite 后需要处理并发读写
2. **AI 调用延迟**: 现有 `st.spinner()` 阻塞 UI，改为异步 API 后前端需处理 Loading/超时/重试
3. **文件上传大小**: 音频文件可能较大 (几十 MB)，需配置 FastAPI 上传限制 + 前端分片上传
4. **向后兼容**: 建议保留 `streamlit_app.py` 可单独运行，新旧两套并存
5. **API Key 安全**: 前端不应暴露 API Key，所有 AI 调用必须通过后端代理
6. **Whisper 模型加载**: `whisper.load_model("base")` 约 145MB，需在 FastAPI 启动时加载，避免请求时加载

---

## 十、预期收益

| 维度 | 改造前 (Streamlit) | 改造后 (HTML + API) |
|------|-------------------|---------------------|
| **首屏加载** | ~3-5s (Python 渲染) | ~0.5-1s (静态文件) |
| **交互响应** | 整页刷新 (2-3s) | AJAX 局部更新 (<0.5s) |
| **并发用户** | 1 (单线程) | 多用户并发 |
| **UI 定制** | 受限于 Streamlit 组件 | 完全自由控制 |
| **API 开放** | 无 | 30+ REST 端点 |
| **部署方式** | `streamlit run` | `uvicorn main:app` 或 Docker |
| **移动端** | 勉强可用 | 响应式适配 |

---

> **下一步**: 请确认以上规划，特别是「第八节」中的技术决策。确认后我将按 Phase 1 开始执行。
