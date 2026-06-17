"""
评分徽章组件 — AI CRM 原型
线索评分可视化：热/温/冷三色徽章
"""

import streamlit as st


def render_score_badge(score: int, level: str, key_prefix: str = "") -> None:
    """
    渲染评分徽章。

    Args:
        score: 分数 (0-100)
        level: 等级 ("hot" / "warm" / "cold")
        key_prefix: 唯一 key 前缀
    """
    if level == "hot":
        color, bg, emoji, label = "#d93025", "#fce8e6", "🔥", "优先跟进"
    elif level == "warm":
        color, bg, emoji, label = "#1a73e8", "#e8f0fe", "🔵", "常规跟进"
    else:
        color, bg, emoji, label = "#5f6368", "#f1f3f4", "⚪", "培育池"

    st.markdown(
        f"""
        <div style="
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            background: {bg};
            color: {color};
            font-weight: bold;
            font-size: 14px;
            border: 1.5px solid {color};
        ">
            {emoji} {score} 分 · {label}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_score_breakdown(breakdown: dict, ai_reason: str = "") -> None:
    """
    渲染评分明细弹窗内容。

    Args:
        breakdown: {"维度": 得分, ...}
        ai_reason: AI 生成的评分理由
    """
    st.markdown("#### 📊 评分明细")
    for dim, sc in breakdown.items():
        max_s = {"职位级别": 30, "公司规模": 25, "行业匹配": 20, "行为信号": 25}.get(dim, 30)
        pct = sc / max_s
        st.progress(pct, text=f"{dim}：{sc}/{max_s}")

    if ai_reason:
        st.markdown("#### 🤖 AI 评分理由")
        st.info(ai_reason)
