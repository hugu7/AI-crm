"""
AI CRM 原型系统 — 主入口
基于 Streamlit 多页面架构 + st.navigation() 中文导航
"""

import streamlit as st
import os, re

# ── 页面配置 ──────────────────────────────────────────
st.set_page_config(
    page_title="AI CRM 原型系统",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── 初始化 session state ──────────────────────────────
from src.utils.session import init_session
init_session()

# ═══════════════════════════════════════════════════════
# 导航定义（中文标签）
# ═══════════════════════════════════════════════════════
NAV_PAGES = [
    st.Page("pages/0_🏠_home.py", title="AI CRM 原型系统", icon="🤖", default=True),
    st.Page("pages/1_📊_dashboard.py", title="数据看板", icon="📊"),
    st.Page("pages/2_👥_customers.py", title="客户管理", icon="👥"),
    st.Page("pages/3_📈_sales_funnel.py", title="销售漏斗", icon="📈"),
    st.Page("pages/4_📋_contacts.py", title="联系人管理", icon="📋"),
    st.Page("pages/5_🎫_tickets.py", title="工单管理", icon="🎫"),
    st.Page("pages/6_💬_ai_assistant.py", title="AI 智能助手", icon="💬"),
    st.Page("pages/7_⚙️_settings.py", title="演示控制", icon="⚙️"),
]

pg = st.navigation(NAV_PAGES, position="sidebar")
pg.run()
