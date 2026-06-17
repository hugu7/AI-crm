"""
联系人管理 — AI CRM 原型
联系人列表 + 详情 + 活动时间轴 + 沟通记录抓取
"""

import streamlit as st
import pandas as pd

# ── 初始化 session ────────────────────────────────────
from src.utils.session import init_session, add_contact
init_session()

# ── 全局 UI ───────────────────────────────────────────
from src.utils.ui import inject_global_css, page_header
inject_global_css()

contacts_df: pd.DataFrame = st.session_state.contacts_df
customers_df: pd.DataFrame = st.session_state.customers_df
activities_df: pd.DataFrame = st.session_state.activities_df

# ── 客户名映射 ────────────────────────────────────────
customer_names = dict(zip(customers_df["客户ID"], customers_df["公司名称"]))
contacts_display = contacts_df.copy()
contacts_display["所属公司"] = contacts_display["所属客户ID"].map(customer_names)

# ═══════════════════════════════════════════════════════
page_header("联系人管理", "联系人与沟通记录管理 — 构建完整的客户关系网络", "📋")

# ── 全局搜索导航消费 ──
from src.components.global_search import consume_navigation
nav = consume_navigation("联系人管理")
if nav:
    target_id = nav.get("entity_id")
    if target_id:
        target_row = contacts_df[contacts_df["联系人ID"] == target_id]
        if not target_row.empty:
            target_label = f"{target_row.iloc[0]['姓名']} — {target_row.iloc[0]['职位']}"
            st.session_state.contact_select = target_label

# ═══════════════════════════════════════════════════════
# 搜索 + 筛选
# ═══════════════════════════════════════════════════════
tool_col1, tool_col2 = st.columns([3, 2])

with tool_col1:
    search_term = st.text_input("🔍 搜索姓名或公司", placeholder="输入关键词...")

with tool_col2:
    all_companies = ["全部"] + sorted(contacts_display["所属公司"].dropna().unique().tolist())
    company_filter = st.selectbox("🏢 公司筛选", all_companies)

filtered = contacts_display.copy()
if search_term:
    filtered = filtered[
        filtered["姓名"].str.contains(search_term, case=False) |
        filtered["所属公司"].str.contains(search_term, case=False)
    ]
if company_filter != "全部":
    filtered = filtered[filtered["所属公司"] == company_filter]

st.caption(f"共 {len(filtered)} 位联系人（总计 {len(contacts_df)} 位）")
st.markdown("---")

# ═══════════════════════════════════════════════════════
# 联系人列表 + 详情面板
# ═══════════════════════════════════════════════════════
list_col, detail_col = st.columns([1, 2])

with list_col:
    st.markdown("### 👤 联系人")

    contact_options = {}
    for _, row in filtered.iterrows():
        decision = " ⭐" if row.get("是否决策人") else ""
        label = f"{row['姓名']} — {row['职位']}{decision}"
        contact_options[label] = row["联系人ID"]

    selected_label = st.radio(
        "选择联系人查看详情",
        options=list(contact_options.keys()),
        label_visibility="collapsed",
        key="contact_select",
    )
    selected_id = contact_options.get(selected_label) if selected_label else None

with detail_col:
    if selected_id:
        contact = contacts_df[contacts_df["联系人ID"] == selected_id].iloc[0]
        company_name = customer_names.get(contact["所属客户ID"], "未知")

        # ── 基本信息卡片 ──
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"### {contact['姓名']}")
            st.markdown(f"**🏢 公司**：{company_name}")
            st.markdown(f"**💼 职位**：{contact['职位']}")
            if contact.get("是否决策人"):
                st.markdown("⭐ **关键决策人**")
        with c2:
            st.markdown(f"📞 {contact['电话']}")
            st.markdown(f"📧 {contact['邮箱']}")
            st.markdown(f"💬 {contact['微信']}")

        if contact.get("备注"):
            with st.expander("📝 备注"):
                st.write(contact["备注"])

        st.markdown("---")

        # ── 活动时间轴 ──
        customer_activities = activities_df[activities_df["关联客户ID"] == contact["所属客户ID"]]

        # 类型筛选
        type_filter = st.multiselect(
            "📅 活动类型筛选",
            options=["邮件", "微信", "会议", "电话", "备注"],
            default=["邮件", "微信", "会议", "电话", "备注"],
            key="act_type_filter",
        )
        customer_activities = customer_activities[customer_activities["类型"].isin(type_filter)]

        from src.components.activity_timeline import render_activity_timeline, render_activity_capture_button

        st.markdown("### 📅 沟通记录时间轴")
        render_activity_timeline(customer_activities)

        st.markdown("---")
        render_activity_capture_button(contact["所属客户ID"], company_name)

    else:
        st.info("👈 请从左侧列表选择一位联系人以查看详情")
        st.markdown("""
        ### 功能说明
        - **搜索筛选**：按姓名或公司快速定位联系人
        - **活动时间轴**：查看与该客户的所有沟通记录
        - **AI 抓取**：模拟 AI 自动抓取邮件、微信、日历记录
        - **决策人标记**：⭐ 标记关键决策人
        """)

# ═══════════════════════════════════════════════════════
# 侧边栏 — 新增联系人
# ═══════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ➕ 新增联系人")
    st.markdown("---")

    with st.form("add_contact_form", clear_on_submit=True):
        c_name = st.text_input("👤 姓名 *", placeholder="请输入姓名")
        c_title = st.text_input("💼 职位", placeholder="例如：技术总监")
        c_company = st.selectbox("🏢 所属客户", options=list(customer_names.keys()),
                                  format_func=lambda x: customer_names.get(x, x))
        c_phone = st.text_input("📞 电话", placeholder="选填")
        c_email = st.text_input("📧 邮箱", placeholder="选填")
        c_wechat = st.text_input("💬 微信", placeholder="选填")
        c_decision = st.checkbox("⭐ 标记为决策人")
        c_note = st.text_area("📝 备注", placeholder="选填")

        submitted = st.form_submit_button("✅ 确认新增", type="primary", use_container_width=True)
        if submitted:
            if not c_name.strip():
                st.error("❌ 姓名不能为空")
            else:
                add_contact({
                    "姓名": c_name.strip(),
                    "职位": c_title,
                    "所属客户ID": c_company,
                    "电话": c_phone,
                    "邮箱": c_email,
                    "微信": c_wechat,
                    "是否决策人": c_decision,
                    "备注": c_note,
                })
                st.success(f"✅ 已新增联系人：{c_name.strip()}")
                st.rerun()

    st.markdown("---")
    st.caption(f"📊 当前共 {len(contacts_df)} 位联系人")
