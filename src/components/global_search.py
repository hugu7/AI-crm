"""
全局搜索 UI 组件 — Global Search 🔍
首页搜索框 + 分类结果面板 + 快捷标签 + 导航跳转
"""

import streamlit as st

# ── 搜索示例标签 ──────────────────────────────────────

QUICK_SEARCH_TAGS = [
    "华东区潜在客户",
    "最近有退款工单的客户",
    "张伟负责的高金额商机",
    "互联网行业已签约客户",
    "紧急工单",
    "关键决策人联系人",
]


# ── 主组件 ────────────────────────────────────────────

def render_global_search(key_prefix: str = "global") -> None:
    """
    渲染全局搜索组件：输入框 + 快捷标签 + 搜索结果面板。

    Args:
        key_prefix: Streamlit widget key 前缀（避免多实例冲突）
    """
    # ── 搜索输入区 ──
    search_col1, search_col2 = st.columns([4, 1])
    with search_col1:
        search_query = st.text_input(
            "🔍 AI 全域搜索",
            placeholder="试试：深圳的电商客户 / 最近退款工单 / 张伟的商机…",
            key=f"{key_prefix}_search_input",
            label_visibility="collapsed",
        )
    with search_col2:
        search_clicked = st.button(
            "🔍 搜索", type="primary", use_container_width=True,
            key=f"{key_prefix}_search_btn",
        )

    # ── 快捷标签 ──
    st.caption("💡 试试这些：")
    tag_cols = st.columns(len(QUICK_SEARCH_TAGS))
    for i, tag in enumerate(QUICK_SEARCH_TAGS):
        with tag_cols[i]:
            if st.button(tag, key=f"{key_prefix}_tag_{i}", use_container_width=True):
                st.session_state[f"{key_prefix}_search_input"] = tag
                st.session_state[f"{key_prefix}_trigger"] = tag
                st.rerun()

    # ── 执行搜索（仅按钮点击或上次触发未消费时执行）──
    trigger_query = st.session_state.pop(f"{key_prefix}_trigger", None)
    # 如果用户按了搜索按钮，设置触发
    if search_clicked and search_query:
        trigger_query = search_query

    if trigger_query:
        _render_search_results(trigger_query, key_prefix)


def _render_search_results(query: str, key_prefix: str) -> None:
    """执行搜索并渲染结果面板"""
    # 获取数据
    dfs = _get_all_dataframes()
    if not dfs:
        st.warning("⚠️ 数据未加载，请刷新页面")
        return

    # 判断是否使用 AI（根据演示控制中的 AI 开关）
    ai_enabled = st.session_state.get("ai_enabled", {}).get("nlq", True)

    with st.spinner("🔍 AI 正在理解你的搜索意图并跨模块搜索..."):
        from src.ai.semantic_search import execute_search
        result = execute_search(
            query,
            dfs["customers_df"], dfs["deals_df"],
            dfs["contacts_df"], dfs["tickets_df"], dfs["activities_df"],
            use_ai=ai_enabled,
        )

    st.markdown("---")
    st.markdown(f"### 🔍 搜索结果")

    # AI 理解说明
    if result.get("ai_understanding"):
        st.caption(f"🤖 {result['ai_understanding']}")

    total = result.get("total_count", 0)
    if total == 0:
        st.info('📭 未找到匹配结果。建议尝试：\n- 使用更简短的关键词\n- 尝试行业/区域/状态等筛选词\n- 例如："华东客户"、"退款工单"')
        return

    st.caption(f"共找到 **{total}** 条结果")

    # 分类展示
    results_by_type = result.get("results", {})
    type_config = [
        ("customers", "🏢 客户", "page", "客户管理"),
        ("deals", "📈 商机", "page", "销售漏斗"),
        ("contacts", "📋 联系人", "page", "联系人管理"),
        ("tickets", "🎫 工单", "page", "工单管理"),
        ("activities", "📅 活动", "info", None),
    ]

    for entity_key, label, action_type, target_page in type_config:
        items = results_by_type.get(entity_key, [])
        if not items:
            continue

        with st.expander(f"{label}（{len(items)} 条）", expanded=len(items) <= 5):
            for item in items[:20]:  # 最多显示 20 条
                _render_result_item(item, key_prefix, action_type, target_page)


def _render_result_item(item: dict, key_prefix: str, action_type: str, target_page: str | None) -> None:
    """渲染单条搜索结果"""
    c1, c2 = st.columns([3, 1])

    with c1:
        # 名称 + 副标题
        name = item.get("name", item.get("id", "-"))
        subtitle = item.get("subtitle", "")
        match_reason = item.get("match_reason", "")

        # 高亮类型标签
        type_label = item.get("type", "")
        st.markdown(
            f"**[{type_label}] {name}** "
            f"<span style='color:#5f6368;font-size:0.85rem;'>{subtitle}</span>",
            unsafe_allow_html=True,
        )
        if match_reason:
            st.caption(f"🔗 {match_reason}")

    with c2:
        # 操作按钮
        entity_id = item.get("id", "")
        customer_id = item.get("customer_id", "")

        if action_type == "page" and target_page:
            # 设置导航目标
            nav_key = f"{key_prefix}_nav_{entity_id}"
            if st.button("📍 查看", key=nav_key, use_container_width=True):
                _set_navigation(entity_id, customer_id, target_page, item.get("type", ""))
                st.rerun()
        else:
            # 活动只能查看，不能跳转
            score = item.get("score", 0)
            st.progress(min(score, 1.0), text=f"{score:.0%}")


def _set_navigation(entity_id: str, customer_id: str, target_page: str, entity_type: str) -> None:
    """
    设置导航状态，触发页面跳转 + 自动定位。

    跳转策略：
    - 客户/联系人/工单 → 跳转到对应管理页 + 自动选中
    - 商机 → 跳转到 销售漏斗页 + 自动选中
    - 如果有 customer_id，优先跳转到客户详情
    """
    # 将页面中文名映射到 Streamlit page 路径
    page_map = {
        "客户管理": "pages/2_👥_customers.py",
        "销售漏斗": "pages/3_📈_sales_funnel.py",
        "联系人管理": "pages/4_📋_contacts.py",
        "工单管理": "pages/5_🎫_tickets.py",
    }

    # 设置导航目标
    st.session_state.navigate_to = {
        "page": target_page,
        "page_path": page_map.get(target_page, ""),
        "entity_id": entity_id,
        "customer_id": customer_id,
        "entity_type": entity_type,
    }

    # 尝试跳转
    if target_page in page_map:
        st.switch_page(page_map[target_page])


def _get_all_dataframes() -> dict | None:
    """获取所有数据表"""
    try:
        return {
            "customers_df": st.session_state.customers_df,
            "deals_df": st.session_state.deals_df,
            "contacts_df": st.session_state.contacts_df,
            "tickets_df": st.session_state.tickets_df,
            "activities_df": st.session_state.activities_df,
        }
    except Exception:
        return None


# ── 导航状态消费（由各页面调用） ──────────────────────

def consume_navigation(target_page: str) -> dict | None:
    """
    检查并消费导航状态。如果当前页面匹配导航目标，返回定位信息并清除状态。

    Args:
        target_page: 当前页面的中文名称

    Returns:
        {"entity_id": str, "customer_id": str, "entity_type": str} 或 None
    """
    nav = st.session_state.get("navigate_to")
    if not nav:
        return None

    if nav.get("page") == target_page:
        # 消费后清除
        result = {
            "entity_id": nav.get("entity_id", ""),
            "customer_id": nav.get("customer_id", ""),
            "entity_type": nav.get("entity_type", ""),
        }
        del st.session_state.navigate_to
        return result

    return None
