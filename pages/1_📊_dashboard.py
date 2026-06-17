"""
数据看板 — AI CRM 原型
KPI 指标卡片 + 可视化图表 + 最近活动
"""

import streamlit as st
import pandas as pd

# ── 初始化 session ────────────────────────────────────
from src.utils.session import init_session
init_session()

# ── 全局 UI ───────────────────────────────────────────
from src.utils.ui import inject_global_css, page_header
inject_global_css()

# ── 加载数据 ──────────────────────────────────────────
customers_df: pd.DataFrame = st.session_state.customers_df
deals_df: pd.DataFrame = st.session_state.deals_df
activities_df: pd.DataFrame = st.session_state.activities_df

# ── 导入图表组件 ──────────────────────────────────────
from src.components.charts import (
    compute_kpi_values,
    create_funnel_chart,
    create_trend_chart,
    create_pie_chart,
    create_region_chart,
    create_conversion_gauge,
)

# ── 计算 KPI ──────────────────────────────────────────
kpi = compute_kpi_values(customers_df, deals_df)

# ═══════════════════════════════════════════════════════
page_header("数据看板", "关键业务指标与数据可视化 — 实时监控 CRM 健康度", "📊")

# ═══════════════════════════════════════════════════════
# KPI 指标卡片行
# ═══════════════════════════════════════════════════════
kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)

with kpi_col1:
    st.metric(
        label="🏢 总客户数",
        value=kpi["total_customers"],
        delta=f"+{kpi['new_this_month']} 本月新增",
    )

with kpi_col2:
    st.metric(
        label="💰 成单总额",
        value=f"¥{kpi['total_closed_value']:,.0f}",
        delta=f"{kpi['closed_count']} 单已成交",
    )

with kpi_col3:
    st.metric(
        label="📈 整体转化率",
        value=f"{kpi['conversion_rate']}%",
        delta=f"{kpi['total_deals']} 条商机中",
    )

with kpi_col4:
    recent_customers = activities_df[
        pd.to_datetime(activities_df["日期"]) >= pd.Timestamp.now() - pd.Timedelta(days=30)
    ]["关联客户ID"].nunique()
    st.metric(
        label="🔥 近期活跃客户",
        value=recent_customers,
        delta="近 30 天",
    )

st.markdown("---")

# ═══════════════════════════════════════════════════════
# 图表区域
# ═══════════════════════════════════════════════════════

# 第一行：漏斗图 + 转化率仪表盘
row1_col1, row1_col2 = st.columns([3, 1])
with row1_col1:
    st.plotly_chart(create_funnel_chart(deals_df), use_container_width=True)
with row1_col2:
    st.plotly_chart(create_conversion_gauge(kpi["conversion_rate"]), use_container_width=True)
    st.markdown("### 📋 阶段分布")
    stage_counts = deals_df["阶段"].value_counts()
    for stage, count in stage_counts.items():
        st.markdown(f"- **{stage}**：{count} 条")

# 第二行：趋势图 + 饼图
row2_col1, row2_col2 = st.columns(2)
with row2_col1:
    st.plotly_chart(create_trend_chart(customers_df), use_container_width=True)
with row2_col2:
    st.plotly_chart(create_pie_chart(customers_df), use_container_width=True)

# 第三行：区域分布 + 最近活动
row3_col1, row3_col2 = st.columns(2)
with row3_col1:
    st.plotly_chart(create_region_chart(customers_df), use_container_width=True)
with row3_col2:
    st.markdown("### 📝 最近活动动态")
    recent = activities_df.head(15).copy()
    names_map = dict(zip(customers_df["客户ID"], customers_df["公司名称"]))
    recent["客户名"] = recent["关联客户ID"].map(names_map)
    type_emoji = {"邮件": "📧", "电话": "📞", "会议": "📅", "微信": "💬", "备注": "📝"}
    for _, act in recent.iterrows():
        e = type_emoji.get(act["类型"], "📌")
        st.markdown(
            f"{e} **{act['类型']}** — {act['摘要']}  "
            f"*({act['客户名']} · {act['日期'][:10]})*"
        )

st.markdown("---")
st.caption("💡 提示：数据基于模拟生成。可在 AI 助手页使用自然语言查询更多洞察。")
