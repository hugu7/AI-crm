"""
可复用图表组件 — AI CRM 原型
基于 Plotly 的封装，供各页面调用
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta


# ── 配色方案 ──────────────────────────────────────────

PRIMARY_COLOR = "#1a73e8"
COLORS = ["#1a73e8", "#34a853", "#fbbc04", "#ea4335", "#9c27b0", "#00bcd4", "#ff9800"]
GRAY = "#9aa0a6"


# ── 漏斗图 ────────────────────────────────────────────

def create_funnel_chart(deals_df: pd.DataFrame) -> go.Figure:
    """
    销售漏斗柱状图：按阶段汇总商机数量和金额。
    """
    stage_order = ["线索", "初步接触", "需求分析", "方案报价", "商务谈判", "已成交", "已关闭"]

    # 按阶段统计
    stage_stats = (
        deals_df.groupby("阶段")
        .agg(商机数量=("商机ID", "count"), 总金额=("金额", "sum"))
        .reindex(stage_order)
        .fillna(0)
        .reset_index()
    )

    fig = go.Figure()

    # 柱状图 — 商机数量
    fig.add_trace(go.Bar(
        x=stage_stats["阶段"],
        y=stage_stats["商机数量"],
        name="商机数量",
        marker_color=PRIMARY_COLOR,
        text=stage_stats["商机数量"],
        textposition="outside",
        hovertemplate="阶段: %{x}<br>商机数: %{y} 个<extra></extra>",
    ))

    # 折线 — 总金额
    fig.add_trace(go.Scatter(
        x=stage_stats["阶段"],
        y=stage_stats["总金额"],
        name="总金额 (万元)",
        yaxis="y2",
        mode="lines+markers",
        line=dict(color=COLORS[3], width=2.5),
        marker=dict(size=8),
        hovertemplate="阶段: %{x}<br>金额: ¥%{y:,.0f}<extra></extra>",
    ))

    fig.update_layout(
        title="📈 销售漏斗概览",
        yaxis=dict(title="商机数量（个）", side="left"),
        yaxis2=dict(title="总金额（元）", overlaying="y", side="right"),
        hovermode="x unified",
        legend=dict(orientation="h", y=1.1),
        margin=dict(t=40, b=20, l=40, r=40),
        height=400,
    )

    return fig


# ── 趋势图 ────────────────────────────────────────────

def create_trend_chart(customers_df: pd.DataFrame, months: int = 12) -> go.Figure:
    """
    月度新增客户趋势折线图。
    """
    # 解析创建日期
    df = customers_df.copy()
    df["创建日期"] = pd.to_datetime(df["创建日期"])
    df["月份"] = df["创建日期"].dt.to_period("M").astype(str)

    # 按月统计
    monthly = df.groupby("月份").size().reset_index(name="新增客户数")
    monthly = monthly.sort_values("月份")

    # 取最近 months 个月
    if len(monthly) > months:
        monthly = monthly.tail(months)

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=monthly["月份"],
        y=monthly["新增客户数"],
        mode="lines+markers",
        fill="tozeroy",
        fillcolor="rgba(26,115,232,0.1)",
        line=dict(color=PRIMARY_COLOR, width=2.5),
        marker=dict(size=6, color=PRIMARY_COLOR),
        hovertemplate="%{x}<br>新增: %{y} 家<extra></extra>",
    ))

    fig.update_layout(
        title="📊 月度新增客户趋势",
        xaxis=dict(title=""),
        yaxis=dict(title="新增客户数"),
        hovermode="x unified",
        margin=dict(t=40, b=20, l=40, r=20),
        height=350,
    )

    return fig


# ── 饼图 ──────────────────────────────────────────────

def create_pie_chart(customers_df: pd.DataFrame) -> go.Figure:
    """
    客户行业分布饼图。
    """
    industry_counts = customers_df["行业"].value_counts().reset_index()
    industry_counts.columns = ["行业", "客户数"]

    fig = px.pie(
        industry_counts,
        values="客户数",
        names="行业",
        color_discrete_sequence=COLORS,
        hole=0.4,
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate="行业: %{label}<br>客户数: %{value} 家<br>占比: %{percent}<extra></extra>",
    )

    fig.update_layout(
        title="🏭 客户行业分布",
        margin=dict(t=40, b=20, l=20, r=20),
        height=350,
    )

    return fig


# ── 区域柱状图 ────────────────────────────────────────

def create_region_chart(customers_df: pd.DataFrame) -> go.Figure:
    """
    客户区域分布柱状图。
    """
    region_counts = customers_df["区域"].value_counts().reset_index()
    region_counts.columns = ["区域", "客户数"]

    fig = px.bar(
        region_counts,
        x="区域",
        y="客户数",
        color="区域",
        color_discrete_sequence=COLORS,
        text="客户数",
    )

    fig.update_traces(
        textposition="outside",
        hovertemplate="区域: %{x}<br>客户数: %{y} 家<extra></extra>",
    )

    fig.update_layout(
        title="🗺️ 客户区域分布",
        showlegend=False,
        margin=dict(t=40, b=20, l=40, r=20),
        height=350,
    )

    return fig


# ── 成交概率仪表盘 ────────────────────────────────────

def create_conversion_gauge(rate: float) -> go.Figure:
    """
    成交转化率仪表盘。
    """
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=rate,
        number={"suffix": "%", "font": {"size": 40}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1},
            "bar": {"color": PRIMARY_COLOR},
            "steps": [
                {"range": [0, 30], "color": "rgba(234,67,53,0.2)"},
                {"range": [30, 70], "color": "rgba(251,188,4,0.2)"},
                {"range": [70, 100], "color": "rgba(52,168,83,0.2)"},
            ],
            "threshold": {
                "line": {"color": COLORS[3], "width": 3},
                "thickness": 0.75,
                "value": rate,
            },
        },
    ))

    fig.update_layout(
        margin=dict(t=20, b=0, l=20, r=20),
        height=200,
    )

    return fig


# ── KPI 计算辅助 ──────────────────────────────────────

def compute_kpi_values(customers_df: pd.DataFrame, deals_df: pd.DataFrame) -> dict:
    """
    计算看板 KPI 指标值。
    """
    now = datetime.now()
    this_month_start = now.replace(day=1).strftime("%Y-%m-%d")

    # 总客户
    total_customers = len(customers_df)

    # 本月新增
    new_this_month = len(customers_df[customers_df["创建日期"] >= this_month_start])

    # 成单总额（已成交）
    closed_deals = deals_df[deals_df["阶段"] == "已成交"]
    total_closed_value = closed_deals["金额"].sum()

    # 整体转化率 = 已成交 / 非线索总数
    non_lead = deals_df[deals_df["阶段"] != "线索"]
    if len(non_lead) > 0:
        conversion_rate = round(len(closed_deals) / len(deals_df) * 100, 1)
    else:
        conversion_rate = 0.0

    return {
        "total_customers": total_customers,
        "new_this_month": new_this_month,
        "total_closed_value": total_closed_value,
        "conversion_rate": conversion_rate,
        "closed_count": len(closed_deals),
        "total_deals": len(deals_df),
    }
