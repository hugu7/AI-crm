"""
首页 — AI CRM 原型系统
"""

import streamlit as st
import os, re

# ── 初始化 session ────────────────────────────────────
from src.utils.session import init_session
init_session()

# ── API 状态 ──────────────────────────────────────────
from src.ai.deepseek_client import check_api_status
api_status = check_api_status()

_qwen_key_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "qwen_api_key.txt")
try:
    with open(_qwen_key_file, "rb") as _f:
        _raw = _f.read()
    _clean = bytes(b for b in _raw if 32 <= b <= 126 or b in (10, 13)).decode("ascii")
    _m = re.search(r'sk-[a-zA-Z0-9._-]{5,200}', _clean)
    if _m:
        qwen_status = {"ok": True, "message": "Qwen API connected", "model": "qwen-vl-max"}
    else:
        qwen_status = {"ok": False, "message": "No valid key found"}
except Exception as e:
    qwen_status = {"ok": False, "message": str(e)[:80]}

# ── 数据统计 ──────────────────────────────────────────
customers_count = len(st.session_state.customers_df)
contacts_count = len(st.session_state.contacts_df)
deals_count = len(st.session_state.deals_df)
tickets_count = len(st.session_state.tickets_df)
activities_count = len(st.session_state.activities_df)

# ── 全局 CSS ──────────────────────────────────────────
from src.utils.ui import inject_global_css
inject_global_css()

st.markdown("""
<style>
    .hero-title { font-size: 2.8rem; font-weight: 700; color: #1a73e8; margin-bottom: 0; }
    .hero-subtitle { font-size: 1.15rem; color: #5f6368; margin-top: 4px; }
    .role-card {
        border: 1px solid #e0e0e0; border-radius: 16px; padding: 24px;
        background: #ffffff; transition: all 0.25s ease; cursor: pointer;
        height: 100%;
    }
    .role-card:hover { border-color: #1a73e8; box-shadow: 0 4px 16px rgba(26,115,232,0.12); transform: translateY(-2px); }
    .role-card .emoji { font-size: 2.6rem; margin-bottom: 8px; }
    .role-card h3 { margin: 0 0 8px 0; color: #202124; }
    .role-card p { color: #5f6368; font-size: 0.9rem; margin: 0; }
    .status-bar { background: #f1f3f4; border-radius: 12px; padding: 16px 20px; margin: 12px 0; }
    .stat-item { text-align: center; }
    .stat-item .label { font-size: 0.8rem; color: #5f6368; }
    .stat-item .value { font-size: 1.1rem; font-weight: 600; color: #202124; }
    .footer-note { text-align: center; color: #9aa0a6; font-size: 0.8rem; margin-top: 24px; }
</style>
""", unsafe_allow_html=True)

# ── Hero 区域 ─────────────────────────────────────────
st.markdown('<p class="hero-title">🤖 AI CRM 原型系统</p>', unsafe_allow_html=True)
st.markdown('<p class="hero-subtitle">智能客户关系管理 — 产品概念验证演示 · DeepSeek + Qwen 双引擎驱动</p>', unsafe_allow_html=True)

st.markdown("---")

# ── 三大角色快速入口 ──────────────────────────────────
st.markdown("### 🎯 选择你的角色，快速开始体验")

role1, role2, role3 = st.columns(3)

with role1:
    st.markdown("""
    <div class="role-card">
        <div class="emoji">💼</div>
        <h3>销售代表</h3>
        <p>
        从 <b>数据看板</b> 了解全局 → 查看 <b>客户详情</b> 并一键 AI 富化 →
        评估 <b>商机评分</b> → 获取 <b>NBA 行动推荐</b>
        </p>
    </div>
    """, unsafe_allow_html=True)
    if st.button("🚀 进入销售工作台", key="sales_entry", use_container_width=True):
        st.switch_page("pages/1_📊_dashboard.py")

with role2:
    st.markdown("""
    <div class="role-card">
        <div class="emoji">🎧</div>
        <h3>客服专员</h3>
        <p>
        在 <b>工单管理</b> 查看待处理工单 → AI <b>自动意图识别</b> 与情绪分析 →
        使用 <b>知识库外脑</b> 获取回答建议 → 快速关闭工单
        </p>
    </div>
    """, unsafe_allow_html=True)
    if st.button("🚀 进入客服工作台", key="service_entry", use_container_width=True):
        st.switch_page("pages/5_🎫_tickets.py")

with role3:
    st.markdown("""
    <div class="role-card">
        <div class="emoji">📊</div>
        <h3>管理者</h3>
        <p>
        在 <b>数据看板</b> 查看 KPI 仪表盘 → 使用 <b>NLQ 数据问答</b> 自由探索 →
        查看 <b>AI 会议纪要</b> 与待办事项 → 全局掌控
        </p>
    </div>
    """, unsafe_allow_html=True)
    if st.button("🚀 进入管理看板", key="mgr_entry", use_container_width=True):
        st.switch_page("pages/1_📊_dashboard.py")

st.markdown("---")

# ── 功能速览 ──────────────────────────────────────────
st.markdown("### ⚡ 核心功能速览")

feat1, feat2, feat3, feat4 = st.columns(4)
with feat1:
    st.markdown("**🏢 核心 CRM**")
    st.caption("数据看板 · 客户管理 · 销售漏斗 · 联系人管理")
with feat2:
    st.markdown("**🤖 AI 智能**")
    st.caption("名片 OCR · 线索评分 · 工单路由 · NLQ 查数据 · 知识库外脑")
with feat3:
    st.markdown("**🔌 双 API 引擎**")
    ds_icon = "✅" if api_status["ok"] else "⚠️"
    qw_icon = "✅" if qwen_status["ok"] else "⚠️"
    st.caption(f"{ds_icon} DeepSeek（文本/NLP） · {qw_icon} Qwen（图像 OCR）")
with feat4:
    st.markdown("**🎭 演示场景**")
    st.caption("默认 · 大客户 · 高压工单 · 季度冲刺 — 一键切换")

st.markdown("---")

# ── 🔍 AI 全域搜索 ────────────────────────────────────
st.markdown("### 🔍 AI 全域语义搜索")
st.caption("用大白话搜索任何内容 — AI 跨客户、商机、联系人、工单、活动五大模块智能查找")

from src.components.global_search import render_global_search
render_global_search(key_prefix="home")

st.markdown("---")

# ── 系统状态栏 ────────────────────────────────────────
st.markdown("### 📡 系统状态")

st.markdown('<div class="status-bar">', unsafe_allow_html=True)
sc1, sc2, sc3, sc4, sc5 = st.columns(5)
with sc1:
    st.markdown('<div class="stat-item"><div class="label">DeepSeek API</div><div class="value">✅ 已连接</div></div>' if api_status["ok"] else
                '<div class="stat-item"><div class="label">DeepSeek API</div><div class="value" style="color:#ea4335;">⚠️ 未配置</div></div>',
                unsafe_allow_html=True)
with sc2:
    st.markdown('<div class="stat-item"><div class="label">Qwen OCR</div><div class="value">✅ 就绪</div></div>' if qwen_status["ok"] else
                '<div class="stat-item"><div class="label">Qwen OCR</div><div class="value" style="color:#ea4335;">⚠️ 未配置</div></div>',
                unsafe_allow_html=True)
with sc3:
    st.metric("客户", customers_count)
with sc4:
    total_data = customers_count + contacts_count + deals_count + tickets_count
    st.metric("数据总量", total_data)
with sc5:
    st.metric("AI 模块", "9+1", delta="DeepSeek+Qwen")
st.markdown('</div>', unsafe_allow_html=True)

st.markdown('<p class="footer-note">💡 提示：左侧导航栏切换功能页面 · 在「⚙️ 演示控制」中切换场景和调节参数</p>', unsafe_allow_html=True)
