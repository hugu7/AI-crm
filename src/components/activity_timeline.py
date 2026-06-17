"""
活动时间轴组件 — AI CRM 原型
垂直时间轴展示沟通记录（邮件、微信、会议、电话、备注）
"""

import streamlit as st
import pandas as pd

# ── 类型配置 ──────────────────────────────────────────

TYPE_CONFIG = {
    "邮件": {"emoji": "📧", "color": "#1a73e8", "bg": "#e8f0fe"},
    "微信": {"emoji": "💬", "color": "#34a853", "bg": "#e6f4ea"},
    "会议": {"emoji": "📅", "color": "#f9ab00", "bg": "#fef7e0"},
    "电话": {"emoji": "📞", "color": "#9334e6", "bg": "#f3e8fd"},
    "备注": {"emoji": "📝", "color": "#5f6368", "bg": "#f1f3f4"},
}


def render_activity_timeline(activities_df: pd.DataFrame, max_items: int = 20) -> None:
    """
    渲染活动时间轴组件。

    Args:
        activities_df: 活动 DataFrame
        max_items: 最大显示条数
    """
    if activities_df.empty:
        st.info("📭 暂无沟通记录")
        return

    df = activities_df.sort_values("日期", ascending=False).head(max_items)

    for _, act in df.iterrows():
        act_type = act.get("类型", "备注")
        cfg = TYPE_CONFIG.get(act_type, TYPE_CONFIG["备注"])

        # 使用 markdown 渲染带颜色标记的时间轴条目
        st.markdown(
            f"""
            <div style="
                border-left: 3px solid {cfg['color']};
                padding: 8px 12px;
                margin: 4px 0;
                background: {cfg['bg']};
                border-radius: 0 8px 8px 0;
            ">
                <strong>{cfg['emoji']} {act_type}</strong> — {act.get('摘要', '')}<br>
                <small style="color: #5f6368;">
                    {act.get('日期', '')[:16]} · {act.get('执行人', '')}
                </small>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_activity_capture_button(customer_id: str, customer_name: str) -> None:
    """
    渲染"AI 抓取沟通记录"按钮。
    点击后模拟抓取过程，新增几条活动记录到 session_state。

    Args:
        customer_id: 关联客户 ID
        customer_name: 客户名称（用于摘要生成）
    """
    import time
    import random
    from datetime import datetime, timedelta
    from src.utils.session import add_activity

    if st.button("📥 AI 抓取沟通记录", type="primary", use_container_width=True):
        with st.spinner("🤖 AI 正在扫描邮箱、微信、日历..."):
            time.sleep(1.5)

        # 模拟生成的活动
        mock_activities = [
            {
                "类型": "邮件",
                "摘要": f"向 {customer_name} 发送了产品更新通知",
                "关联客户ID": customer_id,
                "执行人": random.choice(["张伟", "李娜", "王强"]),
                "日期": (datetime.now() - timedelta(hours=random.randint(1, 48))).strftime("%Y-%m-%d %H:%M"),
                "详情": "邮件包含最新功能说明和操作指南。",
            },
            {
                "类型": "微信",
                "摘要": f"与 {customer_name} 负责人确认了下次会议时间",
                "关联客户ID": customer_id,
                "执行人": random.choice(["赵敏", "陈磊", "刘芳"]),
                "日期": (datetime.now() - timedelta(hours=random.randint(1, 24))).strftime("%Y-%m-%d %H:%M"),
                "详情": "双方约定下周三下午进行产品 Demo 演示。",
            },
            {
                "类型": "会议",
                "摘要": f"与 {customer_name} 进行需求调研会议",
                "关联客户ID": customer_id,
                "执行人": random.choice(["孙涛", "周洋"]),
                "日期": (datetime.now() - timedelta(days=random.randint(1, 7))).strftime("%Y-%m-%d %H:%M"),
                "详情": "深入讨论了客户的技术需求和预算范围。",
            },
        ]

        for act in mock_activities:
            add_activity(act)

        st.success(f"✅ 已抓取 3 条新沟通记录，关联至 {customer_name}")
        st.rerun()
