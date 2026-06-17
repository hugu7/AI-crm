"""
Session 状态管理 — AI CRM 原型
管理 st.session_state 中的数据初始化、访问和修改
"""

import streamlit as st
import pandas as pd
from datetime import datetime

# ── 初始化 ────────────────────────────────────────────

def init_session() -> None:
    """
    初始化所有 session_state 数据结构。
    仅在首次加载时执行，后续页面切换复用已有数据。
    """
    # 标记是否已初始化
    if "initialized" not in st.session_state:
        from src.data.mock_data import (
            generate_customers,
            generate_contacts,
            generate_deals,
            generate_tickets,
            generate_activities,
        )

        st.session_state.customers_df = generate_customers(50)
        st.session_state.contacts_df = generate_contacts(80)
        st.session_state.deals_df = generate_deals(30)
        st.session_state.tickets_df = generate_tickets(20)
        st.session_state.activities_df = generate_activities(50)

        # 额外状态
        st.session_state.todo_list = []  # 待办事项 [{task, assignee, deadline, priority, done}]
        st.session_state.meeting_history = []  # 会议历史 [{会议ID, 客户ID, 客户名称, 日期, 原始文本, 分析结果}]
        st.session_state.ai_enabled = {"ocr": True, "enrich": True, "lead_score": True,
                                        "nba": True, "ticket_route": True, "agent_assist": True,
                                        "nlq": True, "meeting": True,
                                        "outreach": True, "nurture": True}
        st.session_state.ai_delay = 1.0  # AI 响应模拟延迟（秒）
        st.session_state.navigate_to = None  # 全局搜索导航目标 {page, page_path, entity_id, customer_id, entity_type}
        st.session_state.outreach_drafts = {}  # AI 外呼草稿缓存 — {customer_id: {outreach_type: result_dict}}
        st.session_state.nurture_plans = {}     # AI 培育策略缓存 — {customer_id: result_dict}

        st.session_state.initialized = True

        # 加载预置多轮会议演示数据（Phase A Step 2）
        _load_sample_meetings()


def _load_sample_meetings() -> None:
    """加载预置的多轮会议演示数据到 meeting_history。"""
    try:
        from src.ai.meeting_summary import load_sample_multi_round_meetings
        customers_df = st.session_state.customers_df
        sample_records = load_sample_multi_round_meetings(customers_df)
        # 追加到 meeting_history（不覆盖已有数据）
        existing_ids = {m["会议ID"] for m in st.session_state.meeting_history}
        for rec in sample_records:
            if rec["会议ID"] not in existing_ids:
                st.session_state.meeting_history.append(rec)
    except Exception:
        pass  # 静默失败，不影响系统启动


def reset_session() -> None:
    """重置所有数据（重新生成 mock 数据）"""
    # 清除旧数据
    keys_to_clear = ["initialized", "customers_df", "contacts_df", "deals_df",
                     "tickets_df", "activities_df", "todo_list", "meeting_history",
                     "ai_enabled", "ai_delay", "navigate_to",
                     "outreach_drafts", "nurture_plans"]
    for key in keys_to_clear:
        if key in st.session_state:
            del st.session_state[key]
    init_session()


# ── 数据访问辅助函数 ──────────────────────────────────

def get_customer_by_id(customer_id: str) -> dict | None:
    """根据客户ID获取客户信息"""
    df = st.session_state.get("customers_df")
    if df is None:
        return None
    match = df[df["客户ID"] == customer_id]
    if match.empty:
        return None
    return match.iloc[0].to_dict()


def get_contacts_for_customer(customer_id: str) -> pd.DataFrame:
    """获取某个客户的所有联系人"""
    df = st.session_state.get("contacts_df")
    if df is None:
        return pd.DataFrame()
    return df[df["所属客户ID"] == customer_id]


def get_deals_for_customer(customer_id: str) -> pd.DataFrame:
    """获取某个客户的所有商机"""
    df = st.session_state.get("deals_df")
    if df is None:
        return pd.DataFrame()
    return df[df["关联客户ID"] == customer_id]


def get_activities_for_customer(customer_id: str) -> pd.DataFrame:
    """获取某个客户的所有活动记录"""
    df = st.session_state.get("activities_df")
    if df is None:
        return pd.DataFrame()
    return df[df["关联客户ID"] == customer_id]


def get_tickets_for_customer(customer_id: str) -> pd.DataFrame:
    """获取某个客户的所有工单"""
    df = st.session_state.get("tickets_df")
    if df is None:
        return pd.DataFrame()
    return df[df["关联客户ID"] == customer_id]


# ── 数据修改辅助函数 ──────────────────────────────────

def add_customer(customer_data: dict) -> None:
    """新增客户"""
    df = st.session_state.customers_df
    # 生成新 ID
    max_id = 0
    for cid in df["客户ID"]:
        num = int(cid.split("-")[1])
        max_id = max(max_id, num)
    new_id = f"CUST-{max_id + 1:04d}"
    customer_data["客户ID"] = new_id
    customer_data.setdefault("创建日期", datetime.now().strftime("%Y-%m-%d"))
    customer_data.setdefault("最后跟进", datetime.now().strftime("%Y-%m-%d"))

    st.session_state.customers_df = pd.concat(
        [df, pd.DataFrame([customer_data])], ignore_index=True
    )
    return new_id


def add_contact(contact_data: dict) -> str:
    """新增联系人"""
    df = st.session_state.contacts_df
    max_id = 0
    for cid in df["联系人ID"]:
        num = int(cid.split("-")[1])
        max_id = max(max_id, num)
    new_id = f"CONT-{max_id + 1:04d}"
    contact_data["联系人ID"] = new_id

    st.session_state.contacts_df = pd.concat(
        [df, pd.DataFrame([contact_data])], ignore_index=True
    )
    return new_id


def add_deal(deal_data: dict) -> str:
    """新增商机"""
    df = st.session_state.deals_df
    max_id = 0
    for cid in df["商机ID"]:
        num = int(cid.split("-")[1])
        max_id = max(max_id, num)
    new_id = f"DEAL-{max_id + 1:04d}"
    deal_data["商机ID"] = new_id
    deal_data.setdefault("创建日期", datetime.now().strftime("%Y-%m-%d"))

    st.session_state.deals_df = pd.concat(
        [df, pd.DataFrame([deal_data])], ignore_index=True
    )
    return new_id


def add_activity(activity_data: dict) -> str:
    """新增活动记录"""
    df = st.session_state.activities_df
    max_id = 0
    for cid in df["活动ID"]:
        num = int(cid.split("-")[1])
        max_id = max(max_id, num)
    new_id = f"ACT-{max_id + 1:04d}"
    activity_data["活动ID"] = new_id
    activity_data.setdefault("日期", datetime.now().strftime("%Y-%m-%d %H:%M"))

    st.session_state.activities_df = pd.concat(
        [df, pd.DataFrame([activity_data])], ignore_index=True
    )
    # 保持按日期倒序
    st.session_state.activities_df = st.session_state.activities_df.sort_values(
        "日期", ascending=False
    ).reset_index(drop=True)
    return new_id


def add_ticket(ticket_data: dict) -> str:
    """新增工单"""
    df = st.session_state.tickets_df
    max_id = 0
    for cid in df["工单ID"]:
        num = int(cid.split("-")[1])
        max_id = max(max_id, num)
    new_id = f"TKT-{max_id + 1:04d}"
    ticket_data["工单ID"] = new_id
    ticket_data.setdefault("创建日期", datetime.now().strftime("%Y-%m-%d"))

    st.session_state.tickets_df = pd.concat(
        [df, pd.DataFrame([ticket_data])], ignore_index=True
    )
    return new_id


def delete_customer(customer_id: str) -> None:
    """删除客户及关联数据"""
    st.session_state.customers_df = st.session_state.customers_df[
        st.session_state.customers_df["客户ID"] != customer_id
    ]
    st.session_state.contacts_df = st.session_state.contacts_df[
        st.session_state.contacts_df["所属客户ID"] != customer_id
    ]
    st.session_state.deals_df = st.session_state.deals_df[
        st.session_state.deals_df["关联客户ID"] != customer_id
    ]
    st.session_state.activities_df = st.session_state.activities_df[
        st.session_state.activities_df["关联客户ID"] != customer_id
    ]
    st.session_state.tickets_df = st.session_state.tickets_df[
        st.session_state.tickets_df["关联客户ID"] != customer_id
    ]
    # 清理关联的会议记录
    st.session_state.meeting_history = [
        m for m in st.session_state.get("meeting_history", [])
        if m.get("客户ID") != customer_id
    ]


# ── 会议记录管理辅助函数 ──────────────────────────────

def add_meeting_record(customer_id: str, customer_name: str, date: str,
                       raw_text: str, analysis_result: dict) -> str:
    """
    持久化一条会议记录到 meeting_history，并自动追加活动记录。

    Args:
        customer_id: 关联客户ID（可为空字符串表示未关联）
        customer_name: 客户名称
        date: 会议日期 (YYYY-MM-DD)
        raw_text: 原始会议对话文本
        analysis_result: AI 分析结果 dict

    Returns:
        meeting_id: 新生成的会议ID
    """
    # 生成会议ID
    existing = st.session_state.get("meeting_history", [])
    max_id = 0
    for m in existing:
        num = int(m["会议ID"].split("-")[1])
        max_id = max(max_id, num)
    meeting_id = f"MTG-{max_id + 1:04d}"

    record = {
        "会议ID": meeting_id,
        "客户ID": customer_id,
        "客户名称": customer_name,
        "日期": date,
        "原始文本": raw_text,
        "分析结果": analysis_result,
    }
    st.session_state.meeting_history.append(record)

    # 自动追加活动记录到 activities_df
    summary_text = analysis_result.get("会议摘要", "会议纪要")[:80]
    activity_data = {
        "类型": "会议纪要",
        "摘要": f"🤖 AI分析：{summary_text}",
        "关联客户ID": customer_id if customer_id else "",
        "执行人": "AI",
        "日期": f"{date} 09:00",
    }
    add_activity(activity_data)

    return meeting_id


def get_meetings_for_customer(customer_id: str) -> list[dict]:
    """获取某个客户的所有会议记录（按日期倒序）"""
    history = st.session_state.get("meeting_history", [])
    meetings = [m for m in history if m.get("客户ID") == customer_id]
    meetings.sort(key=lambda x: x.get("日期", ""), reverse=True)
    return meetings


def get_all_meetings() -> list[dict]:
    """获取全部会议记录（按日期倒序）"""
    history = st.session_state.get("meeting_history", [])
    return sorted(history, key=lambda x: x.get("日期", ""), reverse=True)


def get_customers_with_meetings() -> list[str]:
    """获取有关联会议的所有客户ID（去重）"""
    history = st.session_state.get("meeting_history", [])
    customer_ids = set()
    for m in history:
        cid = m.get("客户ID", "")
        if cid:
            customer_ids.add(cid)
    return list(customer_ids)


def get_all_dataframes() -> dict:
    """获取所有数据表（供全局搜索等跨模块功能使用）"""
    return {
        "customers_df": st.session_state.get("customers_df"),
        "deals_df": st.session_state.get("deals_df"),
        "contacts_df": st.session_state.get("contacts_df"),
        "tickets_df": st.session_state.get("tickets_df"),
        "activities_df": st.session_state.get("activities_df"),
    }
