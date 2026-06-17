"""
AI 助手 — AI CRM 原型
会议纪要生成 + 自然语言查数据（NLQ）+ 待办管理 + 客户关系健康度
"""

import streamlit as st
import pandas as pd

# ── 初始化 session ────────────────────────────────────
from src.utils.session import init_session, add_meeting_record, get_all_meetings, get_meetings_for_customer
init_session()

# ── 全局 UI ───────────────────────────────────────────
from src.utils.ui import inject_global_css, page_header
inject_global_css()

# ═══════════════════════════════════════════════════════
page_header("AI 智能助手", "会议纪要生成 · 自然语言查数据 · 待办管理 · 客户健康度", "💬")

# ── Tab 切换 ──────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["🎙️ 会议纪要", "💬 数据问答", "✅ 待办清单", "📊 客户关系健康度"])

# ═══════════════════════════════════════════════════════
# Tab 1: 会议纪要
# ═══════════════════════════════════════════════════════
with tab1:
    st.markdown("### 🎙️ AI 会议纪要生成")
    st.caption("粘贴文本或上传录音，AI 自动转录并生成摘要、提取痛点、创建待办事项")

    # ── 客户关联 + 日期选择 ──
    assoc_col1, assoc_col2 = st.columns(2)
    with assoc_col1:
        customers_df = st.session_state.customers_df
        customer_options = ["（不关联客户）"] + [
            f"{row['公司名称']} ({row['客户ID']})"
            for _, row in customers_df.iterrows()
        ]
        selected_customer_display = st.selectbox(
            "🏢 关联客户",
            options=customer_options,
            help="将本次会议关联到具体客户，用于后续关系健康度追踪",
            key="meeting_customer_select",
        )
    with assoc_col2:
        meeting_date = st.date_input(
            "📅 会议日期",
            value=pd.Timestamp.now(),
            key="meeting_date_input",
        )

    # 解析选中的客户ID和名称
    associated_customer_id = ""
    associated_customer_name = ""
    if selected_customer_display != "（不关联客户）":
        # 格式: "公司名称 (CUST-XXXX)"
        import re
        match = re.search(r'\(CUST-\d+\)', selected_customer_display)
        if match:
            associated_customer_id = match.group()[1:-1]  # 去掉括号
            associated_customer_name = selected_customer_display.split(" (")[0]

    input_method = st.radio("输入方式", ["📋 选择预置示例", "✏️ 手动粘贴文本", "🎤 上传录音/视频"], horizontal=True)

    meeting_text = ""

    if input_method == "📋 选择预置示例":
        from src.ai.meeting_summary import SAMPLE_MEETINGS
        sample_choice = st.selectbox(
            "选择会议场景",
            options=list(SAMPLE_MEETINGS.keys()),
            format_func=lambda x: SAMPLE_MEETINGS[x]["label"],
        )
        meeting_text = SAMPLE_MEETINGS[sample_choice]["text"]
        with st.expander("📄 查看原始记录"):
            st.text_area("会议记录", value=meeting_text, height=200, disabled=True)

    elif input_method == "✏️ 手动粘贴文本":
        meeting_text = st.text_area(
            "📝 会议对话文本",
            placeholder="请粘贴会议对话记录...\n例如：\n销售：李总，感谢您的时间...\n客户：我们目前最头疼的是...",
            height=200,
        )

    else:  # 🎤 上传录音/视频
        st.caption("上传会议录音或视频文件，AI 自动转为文字后再分析")
        uploaded_audio = st.file_uploader(
            "选择音频/视频文件",
            type=["mp3", "wav", "m4a", "ogg", "flac", "aac", "wma", "opus", "mp4", "webm", "mov", "avi", "mkv"],
            help="支持 mp3/wav/m4a/ogg/flac 等音频格式，及 mp4/webm/mov 等视频格式（自动提取音频）",
            key="meeting_audio_upload",
        )

        if uploaded_audio is not None:
            file_size_kb = len(uploaded_audio.getvalue()) / 1024
            file_size_mb = file_size_kb / 1024
            size_str = f"{file_size_mb:.1f} MB" if file_size_mb >= 1 else f"{file_size_kb:.0f} KB"

            from src.ai.speech_to_text import is_audio_supported
            if not is_audio_supported(uploaded_audio.name):
                st.warning(f"⚠️ 不支持的格式：{uploaded_audio.name}")
            else:
                st.info(f"📁 {uploaded_audio.name}（{size_str}）— 点击下方按钮开始转录")

                # 转录按钮
                transcribe_key = f"transcribe_{uploaded_audio.name}"
                if st.button("🎤 开始语音转文字", type="secondary", key=transcribe_key):
                    with st.spinner("🎤 Whisper base 模型正在转录，请耐心等待..."):
                        from src.ai.speech_to_text import process_audio_file
                        result = process_audio_file(uploaded_audio.getvalue(), uploaded_audio.name)

                        if result["success"]:
                            st.session_state.transcribed_text = result["text"]
                            st.session_state.transcribe_info = f"✅ 转录完成 · 时长 {result['duration_seconds']} 秒 · {result['method']}"
                            st.rerun()
                        else:
                            st.error(f"❌ 转录失败：{result['error']}")
                            st.info("💡 请确认文件格式正确且 FFmpeg 已安装。也可以切换到「手动粘贴文本」模式。")

                # 显示转录结果（如果已完成）
                if "transcribed_text" in st.session_state and st.session_state.transcribed_text:
                    st.success(st.session_state.get("transcribe_info", "✅ 转录完成"))
                    meeting_text = st.text_area(
                        "📝 转录文字（可编辑）",
                        value=st.session_state.transcribed_text,
                        height=200,
                        key="meeting_transcribed_text",
                    )
                else:
                    meeting_text = ""
        else:
            meeting_text = ""

    # ── 分析按钮 ──
    can_analyze = bool(meeting_text.strip())
    if st.button("🤖 AI 分析会议", type="primary", use_container_width=True, disabled=not can_analyze):
        with st.spinner("🤖 DeepSeek AI 正在分析会议内容..."):
            from src.ai.meeting_summary import generate_meeting_summary, save_meeting_record as _save_mtg
            result = generate_meeting_summary(meeting_text)
            st.session_state.meeting_result = result

            # 自动持久化到 meeting_history
            date_str = meeting_date.strftime("%Y-%m-%d")
            mtg_id = _save_mtg(
                associated_customer_id,
                associated_customer_name,
                date_str,
                meeting_text,
                result,
            )
            if associated_customer_id:
                st.success(f"✅ 已存档至客户「{associated_customer_name}」的沟通档案（{mtg_id}）")
            else:
                st.info(f"📋 会议已存档（{mtg_id}），可在历史会议列表查看。建议关联客户以便追踪关系健康度。")

    if "meeting_result" in st.session_state:
        r = st.session_state.meeting_result

        st.markdown("---")
        st.markdown("### 📊 分析结果")

        # 情绪 + 摘要
        emoji_map = {"积极": "👍", "中性": "😐", "消极": "👎"}
        st.markdown(f"**整体情绪**：{emoji_map.get(r.get('整体情绪', ''), '😐')} {r.get('整体情绪', '')}")
        st.info(r.get("会议摘要", ""))

        # 核心痛点
        if r.get("客户核心痛点"):
            st.markdown("#### 🔴 客户核心痛点")
            for pain in r["客户核心痛点"]:
                st.markdown(f"- {pain}")

        # 竞品
        if r.get("竞品提及"):
            st.markdown("#### ⚔️ 竞品提及")
            for comp in r["竞品提及"]:
                st.markdown(f"- **{comp.get('竞品名称', '')}**：{comp.get('提及内容', '')}")

        # 待办事项
        if r.get("待办事项"):
            st.markdown("#### 📋 待办事项")
            for i, todo in enumerate(r["待办事项"]):
                t_col1, t_col2 = st.columns([4, 1])
                with t_col1:
                    priority_icon = {"高": "🔴", "中": "🟡", "低": "🟢"}
                    pi = priority_icon.get(todo.get("优先级", ""), "⚪")
                    st.markdown(
                        f"{pi} **{todo.get('任务描述', '')}**  "
                        f"— {todo.get('负责人', '')} · {todo.get('截止日期', '')}"
                    )
                with t_col2:
                    task_key = f"meeting_todo_{i}"
                    if st.button("➕ 添加", key=task_key):
                        st.session_state.todo_list.append({
                            "task": todo.get("任务描述", ""),
                            "assignee": todo.get("负责人", ""),
                            "deadline": todo.get("截止日期", ""),
                            "priority": todo.get("优先级", "中"),
                            "done": False,
                            "source": "会议纪要",
                        })
                        st.success("已添加到待办清单")
                        st.rerun()

        # 下一步建议
        if r.get("下一步建议"):
            st.markdown("#### 💡 AI 建议")
            st.success(r["下一步建议"])

    # ── 📋 历史会议列表 ──
    st.markdown("---")
    st.markdown("### 📋 历史会议列表")
    all_meetings = get_all_meetings()
    if not all_meetings:
        st.info("暂无会议记录。分析会议后会自动存档到此处。")
    else:
        # 按客户分组
        from collections import defaultdict
        grouped = defaultdict(list)
        unassociated = []
        for m in all_meetings:
            cid = m.get("客户ID", "")
            if cid:
                grouped[cid].append(m)
            else:
                unassociated.append(m)

        for cid, meetings in grouped.items():
            cname = meetings[0].get("客户名称", cid)
            with st.expander(f"🏢 {cname} — {len(meetings)} 次会议", expanded=False):
                for m in meetings:
                    analysis = m.get("分析结果", {})
                    sentiment = analysis.get("整体情绪", "未分析") if analysis else "未分析"
                    emoji_map = {"积极": "👍", "中性": "😐", "消极": "👎", "未分析": "❓"}
                    st.markdown(
                        f"**{m.get('日期', '')}** {emoji_map.get(sentiment, '❓')} "
                        f"_{sentiment}_ — {m.get('标题', m.get('会议ID', ''))}"
                    )
                    if analysis and analysis.get("会议摘要"):
                        st.caption(f"📝 {analysis['会议摘要'][:120]}...")
                    st.divider()

        if unassociated:
            with st.expander(f"📭 未关联客户 — {len(unassociated)} 次会议", expanded=False):
                for m in unassociated:
                    st.markdown(f"**{m.get('日期', '')}** — {m.get('标题', m.get('会议ID', ''))}")
                    st.divider()

        st.caption(f"📊 共 {len(all_meetings)} 条会议记录")

# ═══════════════════════════════════════════════════════
# Tab 2: 数据问答（NLQ）
# ═══════════════════════════════════════════════════════
with tab2:
    st.markdown("### 💬 自然语言查数据")
    st.caption("用大白话问数据，AI 自动生成图表和结论")

    # 示例问题快捷按钮
    from src.ai.nlq import SAMPLE_QUESTIONS
    st.markdown("**💡 试试这些问题：**")
    q_cols = st.columns(5)
    for i, q in enumerate(SAMPLE_QUESTIONS[:5]):
        with q_cols[i]:
            if st.button(q, key=f"sample_q_{i}", use_container_width=True):
                st.session_state.nlq_query = q
    q_cols2 = st.columns(5)
    for i, q in enumerate(SAMPLE_QUESTIONS[5:]):
        with q_cols2[i]:
            if st.button(q, key=f"sample_q_{i+5}", use_container_width=True):
                st.session_state.nlq_query = q

    # 输入框
    nlq_query = st.text_input(
        "🔍 输入你的问题",
        value=st.session_state.get("nlq_query", ""),
        placeholder="例如：华东区上月新客数量？对比各区域销售额？",
        key="nlq_input",
    )

    if nlq_query:
        with st.spinner("🤖 DeepSeek AI 正在分析数据..."):
            from src.ai.nlq import execute_nlq
            result = execute_nlq(
                nlq_query,
                st.session_state.customers_df,
                st.session_state.deals_df,
                st.session_state.contacts_df,
                st.session_state.activities_df,
                st.session_state.tickets_df,
            )

            if result["success"]:
                st.markdown("---")
                st.markdown(f"**📊 {result.get('chart_title', '查询结果')}**")

                data_result = result["result"]

                # 根据结果类型展示
                if isinstance(data_result, pd.DataFrame) and not data_result.empty:
                    # 图表 + 表格
                    chart_type = result.get("chart_type", "none")
                    if chart_type == "bar" and len(data_result.columns) >= 2:
                        import plotly.express as px
                        fig = px.bar(data_result, x=data_result.columns[0], y=data_result.columns[1],
                                      title=result.get("chart_title", ""))
                        st.plotly_chart(fig, use_container_width=True)
                    elif chart_type == "pie" and len(data_result.columns) >= 2:
                        import plotly.express as px
                        fig = px.pie(data_result, names=data_result.columns[0], values=data_result.columns[1],
                                      title=result.get("chart_title", ""))
                        st.plotly_chart(fig, use_container_width=True)
                    elif chart_type == "line" and len(data_result.columns) >= 2:
                        import plotly.express as px
                        fig = px.line(data_result, x=data_result.columns[0], y=data_result.columns[1],
                                       title=result.get("chart_title", ""))
                        st.plotly_chart(fig, use_container_width=True)

                    st.dataframe(data_result, use_container_width=True, hide_index=True)

                elif isinstance(data_result, (int, float, str)):
                    st.metric(label="查询结果", value=data_result)

                else:
                    st.write(data_result)

                if result.get("conclusion"):
                    st.success(f"💡 {result['conclusion']}")
                if result.get("explanation"):
                    st.caption(f"📝 {result['explanation']}")

            else:
                st.error(f"❌ {result.get('error', '查询失败')}")
                st.info("💡 请尝试：'华东区有多少客户？' 或 '各行业客户数量'")

# ═══════════════════════════════════════════════════════
# Tab 3: 待办清单
# ═══════════════════════════════════════════════════════
with tab3:
    st.markdown("### ✅ 待办清单")

    if "todo_list" not in st.session_state:
        st.session_state.todo_list = []

    todos = st.session_state.todo_list

    if not todos:
        st.info("📭 暂无待办事项。在「会议纪要」Tab 中生成并添加。")

    for i, todo in enumerate(todos):
        done = todo.get("done", False)
        t_col1, t_col2, t_col3, t_col4 = st.columns([3, 1, 1, 1])
        with t_col1:
            label = f"~~{todo['task']}~~" if done else todo["task"]
            st.markdown(f"{'✅' if done else '⬜'} {label}")
            st.caption(f"👤 {todo.get('assignee', '-')} · 📅 {todo.get('deadline', '-')} · 来源：{todo.get('source', '-')}")
        with t_col2:
            st.markdown(f"{'🔴' if todo.get('priority')=='高' else '🟡' if todo.get('priority')=='中' else '🟢'}")
        with t_col3:
            if st.button("✅" if not done else "↩️", key=f"done_{i}"):
                todos[i]["done"] = not done
                st.rerun()
        with t_col4:
            if st.button("🗑️", key=f"del_{i}"):
                todos.pop(i)
                st.rerun()

    st.markdown("---")
    done_count = sum(1 for t in todos if t.get("done"))
    total = len(todos)
    if total > 0:
        st.progress(done_count / total, text=f"完成进度：{done_count}/{total}")

# ═══════════════════════════════════════════════════════
# Tab 4: 客户关系健康度
# ═══════════════════════════════════════════════════════
with tab4:
    st.markdown("### 📊 客户关系健康度")
    st.caption("基于会议记录、商机进展、工单状态等多维数据，AI 综合评估客户关系健康度")

    from src.ai.relationship_health import analyze_all_customers, generate_ai_assessment

    meeting_history = st.session_state.get("meeting_history", [])
    if not meeting_history:
        st.info("📭 暂无会议记录。在「会议纪要」Tab 中分析并关联客户后，健康度报告将自动生成。")
        st.markdown("""
        ### 如何使用
        1. 前往 **🎙️ 会议纪要** Tab
        2. 粘贴会议对话记录
        3. 选择关联的客户
        4. 点击「AI 分析会议」
        5. 返回本 Tab 查看该客户的健康度变化
        """)
    else:
        # 批量分析
        with st.spinner("🔍 正在分析客户关系数据..."):
            summaries = analyze_all_customers(
                meeting_history,
                st.session_state.activities_df,
                st.session_state.deals_df,
                st.session_state.tickets_df,
            )

        if not summaries:
            st.info("📭 所有会议均未关联客户。请在会议分析时选择关联客户。")
        else:
            # ── 顶部概览卡片 ──
            level_counts = {"优秀": 0, "良好": 0, "一般": 0, "风险": 0, "危险": 0}
            for s in summaries:
                level = s.get("健康度等级", "")
                if level in level_counts:
                    level_counts[level] += 1

            card_cols = st.columns(5)
            level_config = [
                ("优秀", "🟢", "#34a853"),
                ("良好", "🔵", "#4285f4"),
                ("一般", "🟡", "#f9ab00"),
                ("风险", "🟠", "#ea4335"),
                ("危险", "🔴", "#c5221f"),
            ]
            for i, (level, icon, color) in enumerate(level_config):
                with card_cols[i]:
                    st.markdown(
                        f"<div style='text-align:center;padding:10px;border:1px solid {color};"
                        f"border-radius:8px;'><span style='font-size:24px;'>{icon}</span><br>"
                        f"<b style='color:{color};'>{level}</b><br>"
                        f"<span style='font-size:24px;'>{level_counts[level]}</span></div>",
                        unsafe_allow_html=True,
                    )

            st.markdown("---")

            # ── 排行榜表格 ──
            st.markdown("#### 📈 客户健康度排行榜")

            # 筛选
            filter_col1, filter_col2 = st.columns([2, 3])
            with filter_col1:
                level_filter = st.selectbox(
                    "按等级筛选", ["全部", "优秀", "良好", "一般", "风险", "危险"],
                    key="health_level_filter",
                )
            with filter_col2:
                search_health = st.text_input("🔍 搜索客户", key="health_search")

            filtered = summaries
            if level_filter != "全部":
                filtered = [s for s in filtered if s.get("健康度等级") == level_filter]
            if search_health:
                filtered = [
                    s for s in filtered
                    if search_health.lower() in s.get("客户名称", "").lower()
                ]

            st.caption(f"共 {len(filtered)} 位客户（总计 {len(summaries)} 位）")

            # 渲染每位客户
            for s in filtered:
                score = s["健康度评分"]
                level = s["健康度等级"]
                color = s["健康度颜色"]
                icon = s["健康度图标"]
                trend = s["趋势箭头"]
                meetings_count = s["会议总数"]
                last_date = s.get("最近会议日期", "-")

                # 分数进度条颜色
                if score >= 70:
                    bar_color = "green"
                elif score >= 50:
                    bar_color = "orange"
                else:
                    bar_color = "red"

                with st.expander(
                    f"{icon} **{s.get('客户名称', '未知')}** — {score}分 {trend} | "
                    f"{meetings_count}次会议 | 最近：{last_date}",
                    expanded=False,
                ):
                    rcol1, rcol2 = st.columns([1, 2])

                    with rcol1:
                        st.markdown(f"### {icon} {score}/100")
                        st.progress(score / 100, text=f"{level}")
                        st.caption(f"趋势：{trend}")

                        # 评分明细
                        st.markdown("**评分明细**")
                        for dim, detail in s.get("评分明细", {}).items():
                            st.markdown(
                                f"- {dim}：{detail['得分']}/{detail['满分']} — "
                                f"*{detail['说明']}*"
                            )

                        # 风险信号
                        risk_signals = s.get("风险信号", [])
                        if risk_signals:
                            st.markdown("**⚠️ 风险信号**")
                            for sig in risk_signals:
                                st.warning(sig)

                    with rcol2:
                        # 情绪走势图
                        sentiment_data = s.get("情绪走势", [])
                        if len(sentiment_data) >= 2:
                            import plotly.express as px
                            sentiment_scores = {"积极": 3, "中性": 2, "消极": 1, "未知": 0}
                            chart_data = pd.DataFrame([
                                {"日期": x["日期"], "情绪分数": sentiment_scores.get(x["情绪"], 0),
                                 "情绪": x["情绪"]}
                                for x in sentiment_data
                            ])
                            fig = px.line(
                                chart_data, x="日期", y="情绪分数",
                                title="📈 情绪走势",
                                markers=True,
                                color_discrete_sequence=["#4285f4"],
                            )
                            fig.update_layout(height=200, margin=dict(l=0, r=0, t=30, b=0))
                            fig.update_yaxes(range=[0, 4], tickvals=[1, 2, 3], ticktext=["消极", "中性", "积极"])
                            st.plotly_chart(fig, use_container_width=True)

                        # 沟通频次图
                        freq_data = s.get("沟通频次", [])
                        if freq_data:
                            chart_data2 = pd.DataFrame(freq_data)
                            fig2 = px.bar(
                                chart_data2, x="月份", y="会议次数",
                                title="📊 月度沟通频次",
                                color_discrete_sequence=["#34a853"],
                            )
                            fig2.update_layout(height=200, margin=dict(l=0, r=0, t=30, b=0))
                            st.plotly_chart(fig2, use_container_width=True)

                        # 痛点演变
                        pain = s.get("痛点演变", {})
                        if pain.get("已解决") or pain.get("新增") or pain.get("持续"):
                            st.markdown("**🔄 痛点演变**")
                            pc1, pc2, pc3 = st.columns(3)
                            with pc1:
                                st.markdown(f"✅ 已解决：{len(pain.get('已解决', []))}")
                            with pc2:
                                st.markdown(f"🆕 新增：{len(pain.get('新增', []))}")
                            with pc3:
                                st.markdown(f"🔄 持续：{len(pain.get('持续', []))}")

                        # 竞品追踪
                        comps = s.get("竞品追踪", [])
                        if comps:
                            st.markdown("**⚔️ 竞品追踪**")
                            for comp in comps:
                                st.markdown(
                                    f"- **{comp['竞品名称']}**：提及{comp['提及次数']}次 "
                                    f"（{comp['首次提及']} ~ {comp['最近提及']}）"
                                )

                    # AI 综合评语按钮
                    st.markdown("---")
                    ai_col1, ai_col2 = st.columns([1, 3])

                    # 初始化 AI 评估缓存
                    if "ai_health_assessments" not in st.session_state:
                        st.session_state.ai_health_assessments = {}

                    with ai_col1:
                        if st.button("🤖 AI 综合评语", key=f"ai_health_{s['客户ID']}", type="secondary"):
                            with st.spinner("🤖 DeepSeek AI 正在生成综合评语..."):
                                ai_result = generate_ai_assessment(s)
                                st.session_state.ai_health_assessments[s["客户ID"]] = ai_result
                            st.rerun()
                    with ai_col2:
                        cached = st.session_state.ai_health_assessments.get(s["客户ID"], {})
                        if cached.get("综合评语"):
                            st.success(cached["综合评语"])
                            if cached.get("关键发现"):
                                for finding in cached["关键发现"]:
                                    st.markdown(f"🔍 {finding}")
                            if cached.get("建议行动"):
                                st.info(f"💡 {cached['建议行动']}")
