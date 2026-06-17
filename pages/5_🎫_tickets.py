"""
工单管理 — AI CRM 原型
智能工单路由 + 意图识别 + 情绪分析 + 知识库外脑
"""

import streamlit as st
import pandas as pd

# ── 初始化 session ────────────────────────────────────
from src.utils.session import init_session, add_ticket
init_session()

# ── 全局 UI ───────────────────────────────────────────
from src.utils.ui import inject_global_css, page_header
inject_global_css()

tickets_df: pd.DataFrame = st.session_state.tickets_df
customers_df: pd.DataFrame = st.session_state.customers_df
customer_names = dict(zip(customers_df["客户ID"], customers_df["公司名称"]))

tickets_display = tickets_df.copy()
tickets_display["客户名称"] = tickets_display["关联客户ID"].map(customer_names)

# ═══════════════════════════════════════════════════════
page_header("工单管理", "智能工单路由 — AI 自动识别意图、分析情绪、推荐分配", "🎫")

# ── 全局搜索导航消费 ──
from src.components.global_search import consume_navigation
nav = consume_navigation("工单管理")
highlight_ticket_id = ""
if nav:
    highlight_ticket_id = nav.get("entity_id", "")
    if highlight_ticket_id:
        st.success(f"🔍 已定位到工单：{highlight_ticket_id}")

# ═══════════════════════════════════════════════════════
# 工单列表
# ═══════════════════════════════════════════════════════
st.markdown("### 📋 工单列表")

# 添加路由分析结果列
if "ticket_routing" not in st.session_state:
    st.session_state.ticket_routing = {}  # {ticket_id: routing_result}

for _, t in tickets_display.iterrows():
    tid = t["工单ID"]
    routing = st.session_state.ticket_routing.get(tid)
    is_highlighted = (tid == highlight_ticket_id)

    t_col1, t_col2, t_col3 = st.columns([4, 1, 1])
    with t_col1:
        prefix = "🔍 " if is_highlighted else ""
        hl_style = "background:#e8f0fe;border-left:4px solid #1a73e8;padding:4px 8px;border-radius:4px;" if is_highlighted else ""
        if hl_style:
            st.markdown(f"<div style='{hl_style}'>**{prefix}{t['标题']}** — {t['客户名称']}</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"**{t['标题']}** — {t['客户名称']}")
        st.caption(t["内容"][:80] + "..." if len(t["内容"]) > 80 else t["内容"])
    with t_col2:
        st.markdown(f"{t['状态']} · {t['优先级']}")
        if routing:
            from src.ai.ticket_routing import INTENT_COLORS, EMOTION_EMOJI
            intent = routing.get("意图分类", "")
            emotion = routing.get("情绪判断", "")
            color = INTENT_COLORS.get(intent, "#5f6368")
            emoji = EMOTION_EMOJI.get(emotion, "😐")
            st.markdown(
                f"<span style='background:{color}22;color:{color};padding:2px 8px;border-radius:10px;font-size:12px;'>"
                f"{intent}</span> {emoji}",
                unsafe_allow_html=True,
            )
    with t_col3:
        if not routing:
            if st.button("🤖 分析", key=f"analyze_{tid}"):
                with st.spinner("AI 分析中..."):
                    from src.ai.ticket_routing import analyze_ticket
                    result = analyze_ticket(t["内容"])
                    st.session_state.ticket_routing[tid] = result
                st.rerun()
        else:
            if st.button("📋 详情", key=f"detail_{tid}"):
                st.session_state.selected_ticket = tid

    if routing and st.session_state.get("selected_ticket") == tid:
        with st.expander("🤖 AI 分析详情", expanded=True):
            rc1, rc2 = st.columns(2)
            with rc1:
                st.markdown(f"**意图**：{routing.get('意图分类', '')}")
                st.markdown(f"**情绪**：{routing.get('情绪判断', '')}")
                st.markdown(f"**紧急**：{routing.get('紧急程度', '')}")
            with rc2:
                st.markdown(f"**推荐处理组**：{routing.get('推荐处理组', '')}")
                st.markdown(f"**推荐处理人**：{routing.get('推荐处理人', '')}")
                st.markdown(f"**理由**：{routing.get('路由理由', '')}")
            if routing.get("建议回复话术"):
                st.info(f"💬 {routing['建议回复话术']}")

    st.divider()

# ═══════════════════════════════════════════════════════
# 侧边栏 — 新建工单 + 知识库外脑
# ═══════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ➕ 新建工单")
    st.markdown("---")

    with st.form("add_ticket_form", clear_on_submit=True):
        t_title = st.text_input("📛 标题 *", placeholder="如：系统登录异常")
        t_customer = st.selectbox("🏢 关联客户", options=list(customer_names.keys()),
                                   format_func=lambda x: customer_names.get(x, x))
        t_content = st.text_area("📝 内容 *", placeholder="请详细描述问题...", height=100)
        t_priority = st.selectbox("⚡ 优先级", ["普通", "高", "紧急"])

        submitted = st.form_submit_button("✅ 提交工单", type="primary", use_container_width=True)
        if submitted:
            if not t_title.strip() or not t_content.strip():
                st.error("❌ 标题和内容不能为空")
            else:
                add_ticket({
                    "标题": t_title.strip(),
                    "内容": t_content.strip(),
                    "关联客户ID": t_customer,
                    "状态": "待处理",
                    "优先级": t_priority,
                    "处理人": "待分配",
                    "处理组": "待分配",
                })
                st.success("✅ 工单已创建")

                # 自动触发 AI 分析
                from src.ai.ticket_routing import analyze_ticket
                # 获取刚创建的工单 ID
                new_tickets = st.session_state.tickets_df
                latest_id = new_tickets.iloc[-1]["工单ID"]
                with st.spinner("🤖 AI 自动分析中..."):
                    routing_result = analyze_ticket(t_content.strip())
                    st.session_state.ticket_routing[latest_id] = routing_result
                st.rerun()

    st.markdown("---")

    # ── 🤖 知识库外脑（Step 14） ──
    st.markdown("## 🧠 知识库外脑")
    st.caption("AI 实时辅助回答")

    kb_query = st.text_input("🔍 输入客户问题", placeholder="如：如何导入客户数据？", key="kb_query")

    if kb_query:
        from src.ai.agent_assist import search_knowledge_base, generate_answer_suggestion

        matches = search_knowledge_base(kb_query, top_k=5)

        if matches:
            st.markdown("#### 📚 相关知识库条目")
            for m in matches[:3]:
                with st.expander(f"📌 {m['item']['question']} ({m['item']['category']})"):
                    st.markdown(m["item"]["answer"])

            if st.button("🤖 AI 综合建议", type="secondary", use_container_width=True):
                with st.spinner("生成中..."):
                    suggestion = generate_answer_suggestion(kb_query, matches)
                    st.success(suggestion)
        else:
            st.info("未找到相关知识库条目，建议转人工")

    st.markdown("---")
    st.caption(f"📊 当前共 {len(tickets_df)} 条工单 · 知识库 {15} 条 FAQ")
