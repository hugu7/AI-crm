"""
客户信息卡片组件 — AI CRM 原型
可复用的客户详情展示卡片
"""

import streamlit as st
import pandas as pd


def render_customer_card(customer: dict) -> None:
    """
    渲染客户基本信息卡片。

    Args:
        customer: 客户信息字典（来自 customers_df.iloc[].to_dict()）
    """
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(f"**🏢 公司名称**")
        st.markdown(f"### {customer.get('公司名称', '-')}")
        st.markdown(f"**行业**：{customer.get('行业', '-')}")
        st.markdown(f"**区域**：{customer.get('区域', '-')}")

    with col2:
        st.markdown(f"**👥 员工规模**")
        st.markdown(f"## {customer.get('员工规模', '-')}")
        st.markdown(f"**状态**：{_status_badge(customer.get('状态', '-'))}")
        st.markdown(f"**创建日期**：{customer.get('创建日期', '-')}")

    with col3:
        st.markdown(f"**📞 联系方式**")
        st.markdown(f"📞 {customer.get('联系电话', '-')}")
        st.markdown(f"🌐 {customer.get('官网', '-')}")
        st.markdown(f"**最后跟进**：{customer.get('最后跟进', '-')}")

    # 备注
    if customer.get("备注"):
        with st.expander("📝 备注"):
            st.write(customer["备注"])


def render_customer_detail_tabs(
    customer_id: str,
    contacts_df: pd.DataFrame,
    deals_df: pd.DataFrame,
    activities_df: pd.DataFrame,
    customers_df: pd.DataFrame,
) -> None:
    """
    渲染客户详情的 Tab 页签：关联联系人、商机、活动时间轴。

    Args:
        customer_id: 客户 ID
        contacts_df: 联系人 DataFrame
        deals_df: 商机 DataFrame
        activities_df: 活动 DataFrame
        customers_df: 客户 DataFrame（用于获取名称映射）
    """
    tab1, tab2, tab3 = st.tabs(["👥 关联联系人", "📈 关联商机", "📅 活动时间轴"])

    with tab1:
        _render_contacts_tab(customer_id, contacts_df)

    with tab2:
        _render_deals_tab(customer_id, deals_df, customers_df)

    with tab3:
        from src.components.activity_timeline import render_activity_timeline
        customer_activities = activities_df[activities_df["关联客户ID"] == customer_id]

        # 活动类型筛选（与联系人页保持一致）
        type_filter = st.multiselect(
            "📅 活动类型筛选",
            options=["邮件", "微信", "会议", "电话", "备注"],
            default=["邮件", "微信", "会议", "电话", "备注"],
            key=f"act_type_filter_{customer_id}",
        )
        customer_activities = customer_activities[customer_activities["类型"].isin(type_filter)]

        render_activity_timeline(customer_activities)


# ── 内部辅助 ──────────────────────────────────────────

def _status_badge(status: str) -> str:
    """返回带颜色标记的状态文本"""
    colors = {
        "潜在客户": "🔵", "意向客户": "🟡", "合作中": "🟢",
        "已签约": "🟣", "流失": "🔴",
    }
    emoji = colors.get(status, "⚪")
    return f"{emoji} {status}"


def _render_contacts_tab(customer_id: str, contacts_df: pd.DataFrame) -> None:
    """渲染关联联系人 Tab"""
    contacts = contacts_df[contacts_df["所属客户ID"] == customer_id]

    if contacts.empty:
        st.info("暂无关联联系人")
        return

    for _, c in contacts.iterrows():
        decision = "⭐ 决策人" if c.get("是否决策人") else ""
        with st.container():
            cols = st.columns([3, 1])
            with cols[0]:
                st.markdown(f"**{c['姓名']}** — {c['职位']} {decision}")
                st.caption(f"📞 {c['电话']} | 📧 {c['邮箱']} | 💬 {c['微信']}")
            with cols[1]:
                if c.get("备注"):
                    st.caption(f"📝 {c['备注']}")
            st.divider()


def _render_deals_tab(customer_id: str, deals_df: pd.DataFrame, customers_df: pd.DataFrame) -> None:
    """渲染关联商机 Tab"""
    deals = deals_df[deals_df["关联客户ID"] == customer_id]

    if deals.empty:
        st.info("暂无关联商机")
        return

    st.dataframe(
        deals[["商机名称", "金额", "阶段", "预计成交日", "负责人", "成交概率"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "金额": st.column_config.NumberColumn("金额", format="¥%d"),
            "成交概率": st.column_config.ProgressColumn("成交概率", format="%d%%", min_value=0, max_value=100),
        },
    )
