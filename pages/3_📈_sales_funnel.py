"""
销售漏斗 — AI CRM 原型
漏斗图 + 商机列表 + 阶段推进 + 线索评分（预留）
"""

import streamlit as st
import pandas as pd

# ── 初始化 session ────────────────────────────────────
from src.utils.session import init_session, add_deal
init_session()

# ── 全局 UI ───────────────────────────────────────────
from src.utils.ui import inject_global_css, page_header
inject_global_css()

deals_df: pd.DataFrame = st.session_state.deals_df
customers_df: pd.DataFrame = st.session_state.customers_df

# ── 客户名映射 ────────────────────────────────────────
customer_names = dict(zip(customers_df["客户ID"], customers_df["公司名称"]))
deals_df_display = deals_df.copy()
deals_df_display["客户名称"] = deals_df_display["关联客户ID"].map(customer_names)

STAGE_ORDER = ["线索", "初步接触", "需求分析", "方案报价", "商务谈判", "已成交", "已关闭"]

# ═══════════════════════════════════════════════════════
page_header("销售漏斗", "商机追踪与智能评分 — 从线索到成交的全流程管理", "📈")

# ── 全局搜索导航消费 ──
from src.components.global_search import consume_navigation
nav = consume_navigation("销售漏斗")
if nav:
    target_id = nav.get("entity_id")
    if target_id:
        target_row = deals_df[deals_df["商机ID"] == target_id]
        if not target_row.empty:
            cname = customer_names.get(target_row.iloc[0]["关联客户ID"], "")
            target_label = f"{target_row.iloc[0]['商机名称']} ({cname})"
            st.session_state["选择商机进行操作"] = target_label

# ═══════════════════════════════════════════════════════
# 漏斗图（复用 charts.py 组件）
# ═══════════════════════════════════════════════════════
from src.components.charts import create_funnel_chart
st.plotly_chart(create_funnel_chart(deals_df), use_container_width=True)

st.markdown("---")

# ═══════════════════════════════════════════════════════
# 商机列表
# ═══════════════════════════════════════════════════════
list_col, filter_col = st.columns([3, 1])
with filter_col:
    stage_filter = st.selectbox("📌 阶段筛选", ["全部"] + STAGE_ORDER)

filtered_deals = deals_df_display.copy()
if stage_filter != "全部":
    filtered_deals = filtered_deals[filtered_deals["阶段"] == stage_filter]

with list_col:
    st.markdown(f"### 📋 商机列表（共 {len(filtered_deals)} 条）")

st.dataframe(
    filtered_deals[["商机名称", "客户名称", "金额", "阶段", "预计成交日", "负责人", "成交概率"]],
    use_container_width=True, hide_index=True,
    column_config={
        "金额": st.column_config.NumberColumn("金额", format="¥%d"),
        "成交概率": st.column_config.ProgressColumn("成交概率", format="%d%%", min_value=0, max_value=100),
    },
)

# ── 🧠 AI 智能评分 ────────────────────────────────────
st.markdown("---")
st.markdown("### 🧠 AI 智能评分")

from src.ai.lead_scoring import score_lead, generate_scoring_reason
from src.components.score_badge import render_score_badge, render_score_breakdown

if st.button("🔍 对当前商机进行 AI 评分", type="primary"):
    scored = []
    for _, deal in filtered_deals.iterrows():
        customer = customers_df[customers_df["客户ID"] == deal["关联客户ID"]]
        customer_dict = customer.iloc[0].to_dict() if not customer.empty else None
        score_result = score_lead(deal.to_dict(), None, customer_dict)
        scored.append({
            "deal_id": deal["商机ID"],
            "deal_name": deal["商机名称"],
            "customer_name": deal["客户名称"],
            "score": score_result["total_score"],
            "level": score_result["level"],
            "label": score_result["label"],
            "breakdown": score_result["breakdown"],
        })
    st.session_state.deal_scores = scored

if "deal_scores" in st.session_state:
    scores = st.session_state.deal_scores
    # 按分数排序
    scores.sort(key=lambda x: x["score"], reverse=True)

    for s in scores:
        s_col1, s_col2, s_col3 = st.columns([3, 1, 1])
        with s_col1:
            st.markdown(f"**{s['deal_name']}** — {s['customer_name']}")
        with s_col2:
            render_score_badge(s["score"], s["level"])
        with s_col3:
            if st.button("📊 详情", key=f"score_detail_{s['deal_id']}"):
                st.session_state.selected_score = s

        if "selected_score" in st.session_state and st.session_state.selected_score["deal_id"] == s["deal_id"]:
            # 生成 AI 评分理由
            deal_row = deals_df[deals_df["商机ID"] == s["deal_id"]]
            if not deal_row.empty:
                reason = generate_scoring_reason(
                    deal_row.iloc[0].to_dict(), 
                    {"total_score": s["score"], "level": s["level"], "breakdown": s["breakdown"]},
                    s["customer_name"]
                )
            else:
                reason = ""
            render_score_breakdown(s["breakdown"], reason)

st.markdown("---")

# ═══════════════════════════════════════════════════════
# 商机详情 + 阶段推进
# ═══════════════════════════════════════════════════════
st.markdown("### 🔍 商机操作")

deal_options = {}
for _, row in filtered_deals.iterrows():
    deal_options[f"{row['商机名称']} ({row['客户名称']})"] = row["商机ID"]

selected_deal_label = st.selectbox("选择商机进行操作", options=list(deal_options.keys()))
selected_deal_id = deal_options.get(selected_deal_label)

if selected_deal_id:
    deal = deals_df[deals_df["商机ID"] == selected_deal_id].iloc[0]
    current_stage = deal["阶段"]
    current_idx = STAGE_ORDER.index(current_stage) if current_stage in STAGE_ORDER else 0

    op_col1, op_col2, op_col3, op_col4 = st.columns(4)

    with op_col1:
        st.metric("当前阶段", current_stage)
    with op_col2:
        st.metric("商机金额", f"¥{deal['金额']:,.0f}")
    with op_col3:
        st.metric("预计成交", deal["预计成交日"])
    with op_col4:
        st.metric("成交概率", f"{deal['成交概率']}%")

    # 阶段推进按钮
    st.markdown("#### ⏭️ 推进阶段")

    btn_cols = st.columns(len(STAGE_ORDER))
    for i, s in enumerate(STAGE_ORDER):
        with btn_cols[i]:
            disabled = (s == current_stage)
            label = f"{'✅ ' if i <= current_idx else ''}{s}"
            if st.button(label, key=f"stage_{s}", disabled=disabled, use_container_width=True):
                deals_df.loc[deals_df["商机ID"] == selected_deal_id, "阶段"] = s
                if s == "已成交":
                    deals_df.loc[deals_df["商机ID"] == selected_deal_id, "成交概率"] = 100
                st.session_state.deals_df = deals_df
                st.success(f"✅ 商机已推进至「{s}」阶段")
                st.rerun()

# ═══════════════════════════════════════════════════════
# 侧边栏 — 新增商机
# ═══════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ➕ 新增商机")
    st.markdown("---")

    with st.form("add_deal_form", clear_on_submit=True):
        deal_name = st.text_input("📛 商机名称 *", placeholder="例如：XX 公司 SaaS 采购")
        deal_customer = st.selectbox("🏢 关联客户", options=list(customer_names.keys()),
                                      format_func=lambda x: customer_names.get(x, x))
        deal_amount = st.number_input("💰 金额", min_value=0, step=10000, value=50000)
        deal_stage = st.selectbox("📌 阶段", STAGE_ORDER[:6])  # 不允许直接创建已关闭
        deal_close_date = st.date_input("📅 预计成交日")
        deal_owner = st.selectbox("👤 负责人", ["张伟", "李娜", "王强", "赵敏", "陈磊", "刘芳", "孙涛", "周洋"])
        deal_prob = st.slider("🎯 成交概率", 5, 95, 50, 5)
        deal_note = st.text_area("📝 备注", placeholder="选填")

        submitted = st.form_submit_button("✅ 确认新增", type="primary", use_container_width=True)
        if submitted:
            if not deal_name.strip():
                st.error("❌ 商机名称不能为空")
            else:
                add_deal({
                    "商机名称": deal_name.strip(),
                    "关联客户ID": deal_customer,
                    "金额": deal_amount,
                    "阶段": deal_stage,
                    "预计成交日": deal_close_date.strftime("%Y-%m-%d"),
                    "负责人": deal_owner,
                    "成交概率": deal_prob,
                    "备注": deal_note,
                })
                st.success(f"✅ 已新增商机：{deal_name.strip()}")
                st.rerun()

    st.markdown("---")
    st.caption(f"📊 当前共 {len(deals_df)} 条商机")
