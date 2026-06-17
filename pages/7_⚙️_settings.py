"""
演示控制面板 — AI CRM 原型
数据重置 · 场景切换 · AI 模块开关 · 延迟调节
"""

import streamlit as st
import pandas as pd
import random
import time
from datetime import datetime, timedelta

# ── 初始化 session ────────────────────────────────────
from src.utils.session import init_session, reset_session
init_session()

# ── 全局 UI ───────────────────────────────────────────
from src.utils.ui import inject_global_css, page_header
inject_global_css()

page_header("演示控制面板", "原型系统设置 — 数据管理、场景切换、AI 模块控制", "⚙️")

# ═══════════════════════════════════════════════════════
# Section 1: 数据管理
# ═══════════════════════════════════════════════════════
st.markdown("## 📦 数据管理")

data_col1, data_col2 = st.columns(2)

with data_col1:
    st.markdown("### 🔄 一键重置数据")
    st.caption("清除所有自定义数据，重新生成 50 家客户的默认演示数据")

    if st.button("🔄 重置所有数据", type="secondary", use_container_width=True):
        with st.spinner("🔄 正在重新生成数据..."):
            # 清除所有 session 数据（保留设置）
            keys_to_keep = ["initialized", "ai_enabled", "ai_delay", "demo_scenario"]
            for key in list(st.session_state.keys()):
                if key not in keys_to_keep:
                    del st.session_state[key]
            st.session_state.initialized = False
            reset_session()
        st.success("✅ 数据已重置为默认演示数据")
        st.toast("✅ 数据已重置", icon="🔄")
        time.sleep(0.5)
        st.rerun()

with data_col2:
    st.markdown("### 📊 数据统计")
    customers_count = len(st.session_state.customers_df)
    contacts_count = len(st.session_state.contacts_df)
    deals_count = len(st.session_state.deals_df)
    tickets_count = len(st.session_state.tickets_df)
    activities_count = len(st.session_state.activities_df)

    stat_col1, stat_col2, stat_col3 = st.columns(3)
    with stat_col1:
        st.metric("客户", customers_count)
        st.metric("工单", tickets_count)
    with stat_col2:
        st.metric("联系人", contacts_count)
        st.metric("活动", activities_count)
    with stat_col3:
        st.metric("商机", deals_count)

st.markdown("---")

# ═══════════════════════════════════════════════════════
# Section 2: 演示场景切换
# ═══════════════════════════════════════════════════════
st.markdown("## 🎭 演示场景切换")
st.caption("快速切换不同的业务场景数据，适用于不同角色的演示需求")

SCENARIOS = {
    "default": {
        "name": "🏠 默认场景",
        "desc": "标准演示：50客户、80联系人、30商机、20工单",
    },
    "massive": {
        "name": "🏢 大客户场景",
        "desc": "大量数据：100客户、160联系人、60商机、40工单",
    },
    "ticket_storm": {
        "name": "🚨 高压工单",
        "desc": "客服压力测试：50工单（15紧急+20高优）",
    },
    "quarter_end": {
        "name": "📊 季度冲刺",
        "desc": "业绩冲刺：40商机偏后期、高金额、临近成交",
    },
}

current_scenario = st.session_state.get("demo_scenario", "default")

scenario_cols = st.columns(len(SCENARIOS))
for i, (key, sc) in enumerate(SCENARIOS.items()):
    with scenario_cols[i]:
        is_active = current_scenario == key
        border = "2px solid #1a73e8" if is_active else "1px solid #e0e0e0"
        bg = "#e8f0fe" if is_active else "#ffffff"
        st.markdown(f"""
        <div style="
            border: {border}; border-radius: 12px; padding: 16px;
            background: {bg}; text-align: center; min-height: 130px;
        ">
            <strong>{sc['name']}</strong>
            <p style="font-size:12px;color:#5f6368;margin-top:8px;">{sc['desc']}</p>
        </div>
        """, unsafe_allow_html=True)

        btn_label = "✅ 已应用" if is_active else f"应用"
        btn_type = "primary" if not is_active else "secondary"
        if st.button(btn_label, key=f"apply_{key}", use_container_width=True, type=btn_type):
            apply_demo_scenario(key)
            st.success(f"✅ 已切换到「{sc['name']}」")
            st.toast(f"🎭 场景已切换", icon="🎭")
            time.sleep(0.3)
            st.rerun()

st.markdown("---")

# ═══════════════════════════════════════════════════════
# Section 3: 当前数据概览
# ═══════════════════════════════════════════════════════
st.markdown("## 📋 当前数据概览")

cust_df = st.session_state.customers_df
deals_df = st.session_state.deals_df
tickets_df = st.session_state.tickets_df

ov1, ov2, ov3 = st.columns(3)

with ov1:
    st.markdown("#### 📌 客户状态")
    for s, c in cust_df["状态"].value_counts().items():
        st.markdown(f"- {s}：**{c}**")

with ov2:
    st.markdown("#### 📈 商机阶段")
    for s, c in deals_df["阶段"].value_counts().items():
        st.markdown(f"- {s}：**{c}**")
    st.metric("总额", f"¥{deals_df['金额'].sum():,.0f}")

with ov3:
    st.markdown("#### 🎫 工单概览")
    for s, c in tickets_df["状态"].value_counts().items():
        st.markdown(f"- {s}：**{c}**")
    urgent = len(tickets_df[tickets_df["优先级"] == "紧急"])
    st.metric("⚠️ 紧急", f"{urgent} 条", delta="需关注" if urgent > 3 else "正常")

st.markdown("---")

# ═══════════════════════════════════════════════════════
# Section 4: AI 模块开关
# ═══════════════════════════════════════════════════════
st.markdown("## 🔌 AI 功能开关")
st.caption("逐个控制 AI 模块启用/禁用。关闭后对应功能将跳过 API 调用。")

AI_MODULES = {
    "ocr": "📇 名片 OCR",
    "enrich": "✨ 企业富化",
    "lead_score": "🎯 线索评分",
    "nba": "🚀 行动推荐",
    "ticket_route": "🎫 工单路由",
    "agent_assist": "🧠 知识库外脑",
    "nlq": "💬 数据问答",
    "meeting": "🎙️ 会议纪要",
    "outreach": "📧 外呼草稿",
    "nurture": "🌱 培育策略",
}

if "ai_enabled" not in st.session_state:
    st.session_state.ai_enabled = {k: True for k in AI_MODULES}

ai_cols = st.columns(5)
for i, (key, name) in enumerate(AI_MODULES.items()):
    with ai_cols[i % 5]:
        current_val = st.session_state.ai_enabled.get(key, True)
        new_val = st.toggle(name, value=current_val, key=f"toggle_{key}")
        if new_val != current_val:
            st.session_state.ai_enabled[key] = new_val
            s = "✅ 启用" if new_val else "⛔ 禁用"
            st.toast(f"{s}：{name}", icon="🔌")

qa1, qa2, qa3 = st.columns(3)
with qa1:
    if st.button("✅ 全部启用", use_container_width=True):
        for k in AI_MODULES:
            st.session_state.ai_enabled[k] = True
        st.rerun()
with qa2:
    if st.button("⛔ 全部禁用", use_container_width=True):
        for k in AI_MODULES:
            st.session_state.ai_enabled[k] = False
        st.rerun()
with qa3:
    if st.button("🔄 恢复默认", use_container_width=True):
        st.session_state.ai_enabled = {k: True for k in AI_MODULES}
        st.rerun()

st.markdown("---")

# ═══════════════════════════════════════════════════════
# Section 5: AI 延迟 + API 状态
# ═══════════════════════════════════════════════════════
st.markdown("## ⏱️ 演示参数")

dl1, dl2 = st.columns(2)

with dl1:
    st.markdown("### 🐢 AI 响应延迟")
    st.caption("控制模拟 AI 处理时的等待时间")

    cur_delay = st.session_state.get("ai_delay", 1.0)
    new_delay = st.slider("延迟（秒）", 0.0, 3.0, cur_delay, 0.1,
                           help="0=无延迟，适合快速演示")
    if new_delay != cur_delay:
        st.session_state.ai_delay = new_delay
    st.metric("当前延迟", f"{new_delay:.1f} 秒")

with dl2:
    st.markdown("### 🌐 API 状态")
    from src.ai.deepseek_client import check_api_status
    ds = check_api_status()
    from src.ai.qwen_client import check_qwen_status
    qw = check_qwen_status()

    if ds["ok"]:
        st.success(f"✅ DeepSeek：{ds.get('model', 'connected')}")
    else:
        st.error(f"⚠️ DeepSeek：{ds.get('message', '未配置')}")
    if qw["ok"]:
        st.success("✅ Qwen OCR：qwen-vl-max")
    else:
        st.warning(f"⚠️ Qwen：{qw.get('message', '未配置')}")

    st.markdown("---")
    st.markdown("### 🧹 缓存")
    if st.button("🗑️ 清除 AI 缓存", use_container_width=True):
        for k in ["ocr_result", "enrichment_data", "nba_data", "deal_scores",
                   "ticket_routing", "meeting_result", "nlq_query",
                   "selected_score", "selected_ticket"]:
            st.session_state.pop(k, None)
        st.success("✅ 已清除")
        st.rerun()

st.markdown("---")
st.caption("💡 此页面仅用于原型演示。生产环境需权限控制。")


# ═══════════════════════════════════════════════════════
# 场景切换函数
# ═══════════════════════════════════════════════════════

def apply_demo_scenario(scenario_key: str) -> None:
    """应用演示场景，调整 session_state 数据。"""
    from src.data.mock_data import (
        generate_customers, generate_contacts, generate_deals,
        generate_tickets, generate_activities,
    )

    st.session_state.demo_scenario = scenario_key

    if scenario_key == "default":
        reset_session()
        return

    elif scenario_key == "massive":
        st.session_state.customers_df = generate_customers(100)
        st.session_state.contacts_df = generate_contacts(160)
        st.session_state.deals_df = generate_deals(60)
        st.session_state.tickets_df = generate_tickets(40)
        st.session_state.activities_df = generate_activities(100)

    elif scenario_key == "ticket_storm":
        st.session_state.customers_df = generate_customers(50)
        st.session_state.contacts_df = generate_contacts(80)
        st.session_state.deals_df = generate_deals(30)
        tickets = generate_tickets(50)
        for i in range(len(tickets)):
            if i < 15:
                tickets.at[i, "优先级"] = "紧急"
                tickets.at[i, "状态"] = "待处理"
            elif i < 35:
                tickets.at[i, "优先级"] = "高"
        st.session_state.tickets_df = tickets
        st.session_state.activities_df = generate_activities(50)

    elif scenario_key == "quarter_end":
        st.session_state.customers_df = generate_customers(50)
        st.session_state.contacts_df = generate_contacts(80)
        deals = generate_deals(40)
        late_stages = ["方案报价", "商务谈判", "已成交"]
        for i in range(len(deals)):
            if i < 20:
                deals.at[i, "阶段"] = random.choice(late_stages)
                deals.at[i, "金额"] = random.randint(200000, 3000000)
                deals.at[i, "成交概率"] = random.randint(60, 98)
                fut = datetime.now() + timedelta(days=random.randint(1, 30))
                deals.at[i, "预计成交日"] = fut.strftime("%Y-%m-%d")
        st.session_state.deals_df = deals
        st.session_state.tickets_df = generate_tickets(20)
        st.session_state.activities_df = generate_activities(50)

    # 保留元状态
    st.session_state.setdefault("todo_list", [])
    st.session_state.setdefault("ai_enabled", {k: True for k in AI_MODULES})
    st.session_state.setdefault("ai_delay", 1.0)
