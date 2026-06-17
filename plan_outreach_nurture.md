# Plan: AI 销售个性化外呼与培育策略

> 状态：已完成 | 最后更新：2026-06-16

---

## TL;DR

为 AI CRM 演示系统新增两个 AI 驱动的销售赋能模块：(1) **AI 邮件/话术草稿生成**——根据客户画像、历史互动、商机阶段，一键生成个性化 outreach 内容；(2) **AI 培育策略建议**——为潜在客户自动生成分阶段培育计划。两者均基于 DeepSeek API，纯 session_state，零数据库依赖。

---

## 一、现状分析

| 当前状态 | 问题 |
|---------|------|
| NBA 推荐有"话术建议"字段，但仅 30 字 | 内容太短，无法实际使用，不能覆盖不同沟通场景 |
| 销售拿到客户信息后需要自己写邮件/话术 | 缺少 AI 辅助内容生成，效率提升有限 |
| 潜在客户无差异化跟进策略 | 同样的"潜在客户"标签，无法知道该用什么节奏、什么内容去培育 |
| 所有 AI 功能集中在"分析"而非"产出" | 缺少 AI 直接产出可用物料的场景 |

---

## 二、目标架构

```
客户详情页 (pages/2_👥_customers.py)
│
├─ [现有] ✨ AI 一键富化
├─ [现有] 🧠 NBA 行动推荐
├─ [现有] 🏥 关系健康度
│
├─ [新增] 📧 AI 外呼草稿 ──────────── src/ai/outreach.py
│   ├─ 场景选择器（初次触达/跟进/方案介绍/异议处理/会议邀约/节日问候）
│   ├─ 目标联系人选择器（默认第一个决策人）
│   ├─ DeepSeek API → 结构化草稿
│   └─ 结果卡片 + 一键复制按钮
│
└─ [新增] 🌱 AI 培育策略 ──────────── src/ai/nurture.py
    ├─ 仅对「潜在客户」「意向客户」状态显示
    ├─ DeepSeek API → 分阶段培育计划
    └─ 时间轴可视化 + 转销售信号
```

---

## 三、分步执行清单（共 5 步）

---

### 🔷 Step 1 — 新建 `src/ai/outreach.py`（AI 外呼草稿生成）

**核心函数**：

```python
def generate_outreach(
    customer: dict,
    contact: dict,
    deals_df,
    activities_df,
    outreach_type: str,
    health_summary: dict = None,
) -> dict
```

**支持的 outreach_type（6 种）**：

| 类型 | 枚举值 | 场景 | AI 生成内容 |
|------|--------|------|-----------|
| 初次触达 | `cold_outreach` | 第一次联系潜在客户 | 主题行 + 自我介绍 + 价值主张 + CTA |
| 跟进推动 | `follow_up` | 已接触但未推进 | 引用上次互动 + 新信息 + 温和施压 |
| 方案介绍 | `proposal_intro` | 发送方案/报价前 | 方案概要 + 痛点回应 + 差异化优势 |
| 异议处理 | `objection_response` | 客户提出异议后 | 同理心 + 论据 + 替代方案 + 风险消除 |
| 会议邀约 | `meeting_invite` | 邀约产品演示/谈判 | 会议价值 + 时间建议 + 议程预告 |
| 节日问候 | `holiday_greeting` | 节日/客户纪念日 | 个性化问候 + 关系维护 + 软性提醒 |

**返回结构**：

```python
{
    "主题行": "【智云科技】针对电商行业物流痛点的解决方案探讨",
    "正文": "王总，您好！\n\n注意到贵司近期在...",
    "关键卖点": ["AI驱动降本30%", "同行业标杆案例", "14天免费试用"],
    "语气风格": "正式专业",
    "行动号召": "方便本周四或周五下午安排15分钟电话沟通吗？",
    "个性化要点": "AI说明：基于客户电商行业背景、最近的物流工单投诉、以及决策人CTO身份，采用技术价值导向的开场...",
}
```

**技术要点**：

| 项目 | 设定 |
|------|------|
| API 调用 | `call_deepseek_json()` |
| temperature | `0.3`（文案需要一定创意） |
| max_tokens | `1024` |
| System Prompt 角色 | 资深 B2B 销售文案专家 |

**构建的上下文包含**：
- 客户公司名称、行业、规模、区域、状态
- 目标联系人姓名、职位、是否决策人
- 关联商机（名称、金额、阶段、成交概率）
- 最近 5 条活动摘要
- 关系健康度摘要（如有会议记录）
- 选择的 outreach 场景说明

**降级策略**：API 不可用时返回预置模板文案（根据 outreach_type 返回对应场景的通用模板）。

---

### 🔷 Step 2 — 新建 `src/ai/nurture.py`（AI 培育策略建议）

**核心函数**：

```python
def generate_nurture_plan(
    customer: dict,
    contacts_df,
    deals_df,
    activities_df,
    meeting_history: list = None,
) -> dict
```

**返回结构**：

```python
{
    "当前阶段评估": "兴趣阶段",
    "阶段判断依据": "客户已主动浏览产品页面并参加过一次线上demo，但尚未明确预算",
    "培育总时长": "4-6周",
    "培育步骤": [
        {
            "周次": 1,
            "目标": "深化产品认知",
            "内容主题": "行业白皮书：《2026电商物流数字化趋势报告》",
            "触达渠道": "邮件",
            "具体建议": "发送行业报告建立专业形象，附上同行业客户案例，邮件末尾引导预约第二次深度demo"
        },
        {
            "周次": 2,
            "目标": "建立信任",
            "内容主题": "客户案例分享 + ROI 测算工具",
            "触达渠道": "微信+电话",
            "具体建议": "微信转发同规模客户的实施案例，电话沟通了解具体痛点，发送定制化ROI计算表"
        },
        {
            "周次": 3,
            "目标": "推动决策",
            "内容主题": "限时优惠 + 决策人专场演示",
            "触达渠道": "会议邀约",
            "具体建议": "邀请CTO参加技术架构专场演示，提供POC试用方案，制造紧迫感"
        }
    ],
    "转销售信号": [
        "客户主动询问价格或合同条款",
        "决策人（CTO/CEO）参与会议",
        "客户要求提供正式报价单",
        "客户询问实施周期和上线时间"
    ],
    "预期转化率提升": "+15%",
    "风险提示": "客户同时接洽竞品，需加快节奏；预算审批可能需要2周",
    "注意事项": "该客户对价格敏感，培育过程中避免过早报价；技术决策人偏好数据驱动的论证方式",
}
```

**技术要点**：

| 项目 | 设定 |
|------|------|
| API 调用 | `call_deepseek_json()` |
| temperature | `0.1`（策略需要严谨） |
| max_tokens | `1536` |
| System Prompt 角色 | B2B 营销自动化策略顾问 |

**构建的上下文包含**：
- 客户行业、规模、状态、创建日期
- 最近活动频率和类型分布
- 是否有关键决策人
- 关联商机数和当前阶段
- 历史会议记录数（如有）
- 行业典型采购周期特征描述

**降级策略**：API 不可用时根据客户状态返回预置的通用培育模板（3-4 步骤）。

---

### 🔷 Step 3 — 修改 `pages/2_👥_customers.py`（UI 集成）

在客户详情面板中，现有 AI 功能区域（富化 → NBA → 健康度）之后，新增两个 Expander。

#### 3.1 📧 AI 外呼草稿 区域

```
位置：健康度区域下方
交互：
  1. st.expander("📧 AI 外呼草稿", expanded=False)
  2. 内部三行：
     Row 1: 场景选择下拉 + 联系人选择下拉
     Row 2: 「🤖 生成外呼草稿」按钮
     Row 3: 结果展示卡片
```

**UI 元素清单**：
- `st.selectbox("📋 沟通场景", ["初次触达", "跟进推动", "方案介绍", "异议处理", "会议邀约", "节日问候"])`
- `st.selectbox("👤 目标联系人", contacts_of_customer, format_func=lambda c: f"{c['姓名']} · {c['职位']}")`
- `st.button("🤖 生成外呼草稿", type="primary")`
- 结果卡片：主题行（粗体）、正文（`st.code` 风格便于复制）、关键卖点（colored tags）、语气标签、CTA、个性化说明（灰色小字）
- `st.button("📋 一键复制正文")` → 使用 `st.code` 自动提供复制功能

**状态缓存**：
```python
# outreach_drafts[customer_id][outreach_type] = result_dict
if "outreach_drafts" not in st.session_state:
    st.session_state.outreach_drafts = {}
```

#### 3.2 🌱 AI 培育策略 区域

```
位置：外呼草稿区域下方
条件：仅当客户状态为「潜在客户」或「意向客户」时显示
交互：
  1. st.expander("🌱 AI 培育策略", expanded=False)
  2. 内部：
     Row 1: 「🤖 生成培育计划」按钮
     Row 2: 培育计划展示
```

**UI 元素清单**：
- `st.button("🤖 生成培育计划", type="primary")`
- 当前阶段评估（带颜色标签）
- 培育时间轴（使用 `st.columns` 水平排列步骤卡片）
- 每个步骤卡片：周次、目标、内容主题、渠道标签
- 转销售信号（用 `st.info` 展示列表）
- 注意事项（用 `st.warning` 展示）
- 风险提示（用 `st.warning` 展示）

**状态缓存**：
```python
# nurture_plans[customer_id] = result_dict
if "nurture_plans" not in st.session_state:
    st.session_state.nurture_plans = {}
```

#### 3.3 AI 开关检查

两个新功能在调用 API 前检查演示控制面板的开关状态：
```python
if not st.session_state.ai_enabled.get("outreach", True):
    st.warning("📧 外呼草稿功能已在演示控制面板中禁用")
    return
```

---

### 🔷 Step 4 — 修改 `src/utils/session.py`（Session 状态初始化）

在 `init_session()` 函数中新增两个 session_state 键：

```python
# AI 外呼草稿缓存 — {customer_id: {outreach_type: result_dict}}
if "outreach_drafts" not in st.session_state:
    st.session_state.outreach_drafts = {}

# AI 培育策略缓存 — {customer_id: result_dict}
if "nurture_plans" not in st.session_state:
    st.session_state.nurture_plans = {}
```

同时将两个新键加入 `ai_enabled` 字典：
```python
st.session_state.ai_enabled = {
    # ... 现有 8 个键 ...
    "outreach": True,
    "nurture": True,
}
```

并在 `reset_session()` 的 `keys_to_clear` 列表中加入 `"outreach_drafts"` 和 `"nurture_plans"`。

---

### 🔷 Step 5 — 修改 `pages/7_⚙️_settings.py`（演示控制面板）

在 AI 模块开关区域新增两项：

```python
AI_MODULES = {
    "ocr": "📇 名片 OCR",
    "enrich": "✨ 企业富化",
    "lead_score": "🎯 线索评分",
    "nba": "🚀 行动推荐",
    "ticket_route": "🎫 工单路由",
    "agent_assist": "🧠 知识库外脑",
    "nlq": "💬 数据问答",
    "meeting": "🎙️ 会议纪要",
    # ── v3.0 新增 ──
    "outreach": "📧 外呼草稿",
    "nurture": "🌱 培育策略",
}
```

开关布局由 8 个（4 列 × 2 行）扩展为 10 个（5 列 × 2 行），并确保 `全部开启` / `全部禁用` / `恢复默认` 按钮覆盖新增项。

---

## 四、架构决策汇总

| 决策 | 说明 |
|------|------|
| **模块独立** | `outreach.py` 和 `nurture.py` 分开，职责清晰，可独立迭代 |
| **UI 放在客户详情页** | 这些是"对特定客户的操作"，详情页比 AI 助手页更符合使用场景 |
| **使用 `call_deepseek_json()`** | 返回结构化 JSON，便于 UI 分区域展示 |
| **结果缓存到 session_state** | 同会话内不重复调 API，切换客户后保留已生成内容 |
| **outreach 温度 0.3** | 文案需要一定创意，不能太死板 |
| **nurture 温度 0.1** | 策略建议需要严谨性 |
| **联系人选择器** | outreach 需要知道"发给谁"，默认选第一个决策人 |
| **培育策略仅潜在/意向客户** | 已签约客户不需要培育，逻辑自洽 |
| **不新增 DataFrame** | 纯 AI 生成内容，不扩展数据模型 |
| **API 降级策略** | 两个模块都有预置模板，API 不可用时仍可展示基础内容 |

---

## 五、验证清单

- [ ] 1. 启动应用 → 客户管理 → 选中客户 → 看到「📧 AI 外呼草稿」和「🌱 AI 培育策略」两个 Expander
- [ ] 2. 选择一个「潜在客户」→ 展开培育策略 → 点击生成 → 看到阶段评估 + 多步骤时间轴
- [ ] 3. 「已签约」客户不显示培育策略区域
- [ ] 4. 展开外呼草稿 → 切换场景为"初次触达" → 选择联系人 → 点击生成 → 看到正式专业的邮件草稿
- [ ] 5. 切换场景为"异议处理" → 再次生成 → 内容风格明显不同（同理心 + 论据）
- [ ] 6. 切换客户后，已生成的草稿和计划仍可见（缓存生效）
- [ ] 7. 点击「📋 一键复制正文」可复制正文到剪贴板
- [ ] 8. 刷新页面 → 数据重置 → 所有缓存清空 → 重新生成正常
- [ ] 9. 演示控制面板 → 关闭「📧 外呼草稿」→ 客户详情页该区域显示禁用提示
- [ ] 10. 演示控制面板 → 关闭「🌱 培育策略」→ 客户详情页该区域显示禁用提示
- [ ] 11. DeepSeek API 未配置时，两个模块降级显示预置模板内容

---

## 📊 总结

| 步骤 | 内容 | 新建/修改 |
|------|------|----------|
| 1 | `src/ai/outreach.py` — 6 种场景外呼草稿生成 | 新建 |
| 2 | `src/ai/nurture.py` — 分阶段培育计划生成 | 新建 |
| 3 | `pages/2_👥_customers.py` — 客户详情页新增两个 AI 区域 | 修改 |
| 4 | `src/utils/session.py` — 新增 session_state 键 + ai_enabled 扩展 | 修改 |
| 5 | `pages/7_⚙️_settings.py` — AI 开关新增两项 + 列布局调整 | 修改 |

> 共 2 个新建文件 + 3 个修改文件。
