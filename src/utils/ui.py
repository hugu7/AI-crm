"""
UI 工具 — AI CRM 原型
共享 CSS 注入、卡片组件、通知样式
"""

import streamlit as st
import time
import random


def inject_global_css() -> None:
    """
    注入全局 CSS 样式，统一各页面视觉效果。
    在每个页面的 st.set_page_config() 之后调用。
    """
    st.markdown("""
    <style>
        /* ── 全局变量 ── */
        :root {
            --primary: #1a73e8;
            --primary-light: #e8f0fe;
            --success: #34a853;
            --warning: #fbbc04;
            --danger: #ea4335;
            --gray-100: #f8f9fa;
            --gray-200: #e8eaed;
            --gray-500: #9aa0a6;
            --gray-700: #5f6368;
            --gray-900: #202124;
            --radius: 12px;
            --shadow: 0 1px 3px rgba(0,0,0,0.08), 0 1px 2px rgba(0,0,0,0.06);
            --shadow-hover: 0 4px 12px rgba(0,0,0,0.1);
        }

        /* ── 页面标题 ── */
        .page-title {
            font-size: 2rem;
            font-weight: 700;
            color: var(--gray-900);
            margin-bottom: 0;
        }
        .page-caption {
            font-size: 0.95rem;
            color: var(--gray-700);
            margin-top: 2px;
            margin-bottom: 16px;
        }

        /* ── 卡片 ── */
        .ui-card {
            border: 1px solid var(--gray-200);
            border-radius: var(--radius);
            padding: 20px;
            background: #ffffff;
            box-shadow: var(--shadow);
            transition: all 0.2s ease;
            margin-bottom: 12px;
        }
        .ui-card:hover {
            box-shadow: var(--shadow-hover);
            border-color: var(--primary);
        }

        /* ── 状态标签 ── */
        .badge {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 20px;
            font-size: 0.78rem;
            font-weight: 500;
        }
        .badge-primary { background: var(--primary-light); color: var(--primary); }
        .badge-success { background: #e6f4ea; color: var(--success); }
        .badge-warning { background: #fef7e0; color: #f9ab00; }
        .badge-danger { background: #fce8e6; color: var(--danger); }

        /* ── 分隔线 ── */
        .ui-divider {
            border: none;
            border-top: 1px solid var(--gray-200);
            margin: 16px 0;
        }

        /* ── 统计数字 ── */
        .stat-number {
            font-size: 1.8rem;
            font-weight: 700;
            color: var(--primary);
        }

        /* ── KPI 卡片覆盖 ── */
        [data-testid="stMetric"] {
            background: #ffffff;
            border: 1px solid var(--gray-200);
            border-radius: var(--radius);
            padding: 12px 16px;
            box-shadow: var(--shadow);
        }

        /* ── 按钮增强 ── */
        .stButton > button {
            border-radius: 8px !important;
            font-weight: 500 !important;
            transition: all 0.2s ease !important;
        }
        .stButton > button:hover {
            transform: translateY(-1px);
            box-shadow: var(--shadow-hover);
        }

        /* ── Expander 增强 ── */
        [data-testid="stExpander"] {
            border: 1px solid var(--gray-200) !important;
            border-radius: var(--radius) !important;
            box-shadow: var(--shadow);
        }

        /* ── Dataframe 增强 ── */
        [data-testid="stDataFrame"] {
            border-radius: var(--radius) !important;
            overflow: hidden;
        }

        /* ── 侧边栏增强 ── */
        [data-testid="stSidebar"] {
            background: var(--gray-100);
        }

        /* ── 响应式微调 ── */
        @media (max-width: 768px) {
            .page-title { font-size: 1.5rem; }
        }
    </style>
    """, unsafe_allow_html=True)


def page_header(title: str, caption: str, icon: str = "") -> None:
    """
    渲染统一的页面标题。
    """
    prefix = f"{icon} " if icon else ""
    st.markdown(f'<p class="page-title">{prefix}{title}</p>', unsafe_allow_html=True)
    st.markdown(f'<p class="page-caption">{caption}</p>', unsafe_allow_html=True)


def card(content_func, padding: str = "20px", key: str = None) -> None:
    """
    渲染一个卡片容器。
    用法: card(lambda: st.write("内容"))
    """
    card_id = f'card_{key or random.randint(1000,9999)}'
    st.markdown(f'<div class="ui-card" id="{card_id}">', unsafe_allow_html=True)
    content_func()
    st.markdown('</div>', unsafe_allow_html=True)


def badge(text: str, style: str = "primary") -> str:
    """
    返回 HTML 状态标签字符串。
    style: primary / success / warning / danger
    """
    return f'<span class="badge badge-{style}">{text}</span>'


def show_processing(message: str = "AI 处理中...", duration: float = None) -> None:
    """
    统一的 AI 处理动画包装。
    如果提供了 duration，则自动延迟（用于演示）。
    """
    if duration is None:
        duration = st.session_state.get("ai_delay", 1.0)
    with st.spinner(f"🤖 {message}"):
        if duration > 0:
            time.sleep(duration)


def celebrate(condition: bool = True) -> None:
    """成交庆祝动画。"""
    if condition:
        st.balloons()


def toast_success(msg: str) -> None:
    """成功提示。"""
    st.toast(f"✅ {msg}", icon="✅")


def toast_error(msg: str) -> None:
    """错误提示。"""
    st.toast(f"❌ {msg}", icon="❌")
