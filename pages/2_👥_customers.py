"""
客户管理 — AI CRM 原型
客户列表 + 详情面板 + 搜索筛选 + CRUD
"""

import streamlit as st
import pandas as pd

# ── 初始化 session ────────────────────────────────────
from src.utils.session import init_session, add_customer, delete_customer
init_session()

# ── 全局 UI ───────────────────────────────────────────
from src.utils.ui import inject_global_css, page_header
inject_global_css()

customers_df: pd.DataFrame = st.session_state.customers_df
contacts_df: pd.DataFrame = st.session_state.contacts_df
deals_df: pd.DataFrame = st.session_state.deals_df
activities_df: pd.DataFrame = st.session_state.activities_df

# ═══════════════════════════════════════════════════════
page_header("客户管理", "客户档案管理与 AI 智能富化", "👥")

# ── 全局搜索导航消费 ──
from src.components.global_search import consume_navigation
nav = consume_navigation("客户管理")
if nav:
    # 尝试自动选中导航目标
    target_id = nav.get("entity_id") or nav.get("customer_id")
    if target_id:
        # 查找对应的 radio label
        target_row = customers_df[customers_df["客户ID"] == target_id]
        if not target_row.empty:
            target_label = f"{target_row.iloc[0]['公司名称']} ({target_row.iloc[0]['行业']})"
            st.session_state.customer_select = target_label

# ═══════════════════════════════════════════════════════
# 📇 AI 名片识别（OCR — Ollama 视觉模型 + DeepSeek 结构化）
# ═══════════════════════════════════════════════════════
with st.expander("📇 AI 文档智能提取 — 上传文件，AI 自动识别格式并提取信息", expanded=False):

    # ── 状态提示 ──
    from src.ai.qwen_client import check_qwen_status
    from src.ai.document_processor import detect_format, describe_format, FORMAT_LABELS
    qwen_status = check_qwen_status()
    if qwen_status["ok"]:
        st.success("📡 Qwen 视觉模型就绪（qwen-vl-max）· 支持图片/PDF/Word/Excel/文本")
    else:
        st.info("💡 Qwen API 未配置 — 图片和 PDF 将使用降级提取。Word/Excel/文本不受影响。")

    ocr_col1, ocr_col2 = st.columns(2)

    with ocr_col1:
        st.markdown("#### 📤 上传文件")
        uploaded_file = st.file_uploader(
            "上传名片、合同或客户信息文件",
            type=["jpg", "jpeg", "png", "bmp", "webp", "tiff", "pdf", "docx", "xlsx", "xls", "csv", "txt", "md"],
            help="支持格式：图片 (jpg/png/bmp/webp/tiff) · PDF · Word (docx) · Excel (xlsx/xls/csv) · 文本 (txt/md)",
            key="ocr_uploader",
        )

        # ── 格式感知预览区 ──
        if uploaded_file is not None:
            file_bytes = uploaded_file.getvalue()
            doc_type = detect_format(uploaded_file.name, uploaded_file.type)
            label = describe_format(doc_type)
            size_kb = len(file_bytes) / 1024

            # 格式标签
            if doc_type != "unknown":
                st.success(f"✅ 检测到 {label} · {size_kb:.1f} KB")

            # 按格式预览
            if doc_type == "image":
                st.image(uploaded_file, caption=f"预览：{uploaded_file.name}", width=300)
            elif doc_type == "text":
                try:
                    preview = file_bytes.decode("utf-8")[:500]
                    st.text_area("📃 文本预览", value=preview, height=150, disabled=True,
                                  key="text_preview")
                except Exception:
                    st.caption(f"📃 文本文件 · {size_kb:.1f} KB（编码检测中…）")
                    st.info("将自动检测编码（UTF-8/GBK）后提取内容")
            elif doc_type == "pdf":
                st.info(f"📑 {label} · {size_kb:.1f} KB — 将渲染首页后 OCR 识别")
            elif doc_type == "word":
                st.info(f"📝 {label} · {size_kb:.1f} KB — 将提取段落和表格文字")
            elif doc_type == "excel":
                st.info(f"📊 {label} · {size_kb:.1f} KB — 将解析表格并转为文本")
            else:
                st.warning(f"⚠️ 未识别的格式，将尝试作为文本处理")

        st.markdown("#### 或选择示例")
        from src.data.sample_docs import (
            SAMPLE_BUSINESS_CARDS, SAMPLE_CONTRACTS,
            SAMPLE_WORD_DOCS, SAMPLE_EXCEL_DOCS, SAMPLE_PDF_DOCS,
        )

        sample_options = {"none": "— 不使用示例 —"}
        for card in SAMPLE_BUSINESS_CARDS:
            sample_options[card["name"]] = card["label"]
        for contract in SAMPLE_CONTRACTS:
            sample_options[contract["name"]] = contract["label"]
        for wd in SAMPLE_WORD_DOCS:
            sample_options[wd["name"]] = wd["label"]
        for ed in SAMPLE_EXCEL_DOCS:
            sample_options[ed["name"]] = ed["label"]
        for pd_ in SAMPLE_PDF_DOCS:
            sample_options[pd_["name"]] = pd_["label"]

        selected_sample = st.selectbox("选择预置示例", options=list(sample_options.keys()),
                                        format_func=lambda x: sample_options[x])

        # 确定输入
        file_description = None
        file_bytes_for_proc = None
        ocr_filename = ""
        ocr_mime = ""

        if uploaded_file is not None:
            ocr_filename = uploaded_file.name
            ocr_mime = uploaded_file.type
            file_bytes_for_proc = uploaded_file.getvalue()
            file_description = None
        elif selected_sample != "none":
            all_samples = {}
            for group in [SAMPLE_BUSINESS_CARDS, SAMPLE_CONTRACTS,
                          SAMPLE_WORD_DOCS, SAMPLE_EXCEL_DOCS, SAMPLE_PDF_DOCS]:
                for s in group:
                    all_samples[s["name"]] = s
            sample = all_samples.get(selected_sample)
            if sample:
                file_description = sample["description"]
                ocr_filename = sample["label"]
                st.info(f"📄 已选择示例：{sample['label']}")

    with ocr_col2:
        st.markdown("#### 🤖 AI 识别结果")

        can_extract = (uploaded_file is not None) or (selected_sample != "none")
        if can_extract and st.button("🔍 AI 智能提取", type="primary", use_container_width=True):
            if file_bytes_for_proc is not None:
                doc_type = detect_format(ocr_filename, ocr_mime)
                spinner_text = f"🤖 检测到 {describe_format(doc_type)}，正在提取…"
            else:
                spinner_text = "🤖 正在分析预置示例…"

            with st.spinner(spinner_text):
                if file_bytes_for_proc is not None:
                    from src.ai.document_processor import process_document
                    result = process_document(file_bytes_for_proc, ocr_filename, ocr_mime)
                else:
                    from src.ai.ocr_nlp import extract_business_card
                    result = extract_business_card(
                        file_description=file_description,
                        filename=ocr_filename,
                    )
                st.session_state.ocr_result = result

        if "ocr_result" in st.session_state and st.session_state.ocr_result:
            result = st.session_state.ocr_result

            # 显示提取方式 + 格式类型
            method = result.get("提取方式", "")
            fmt = result.get("格式类型", "")
            fmt_label = describe_format(fmt) if fmt else ""
            doc_label = result.get("文档类型", "-")
            st.markdown(f"**文档类型**：{doc_label} | **置信度**：{result.get('置信度', '-')}")
            if method:
                st.caption(f"🔧 {method}")
            if result.get("错误信息"):
                st.warning(f"⚠️ {result['错误信息'][:120]}")

            # 可编辑表单
            with st.form("ocr_confirm_form"):
                name = st.text_input("👤 姓名", value=result.get("姓名", ""))
                title = st.text_input("💼 职位", value=result.get("职位", ""))
                phone = st.text_input("📞 电话", value=result.get("电话", ""))
                email = st.text_input("📧 邮箱", value=result.get("邮箱", ""))
                company = st.text_input("🏢 公司名称", value=result.get("公司名称", ""))
                address = st.text_input("📍 地址", value=result.get("地址", ""))

                if result.get("关键摘要"):
                    st.text_area("📄 关键摘要", value=result["关键摘要"], height=60, disabled=True)

                # 多人信息提示
                multi = result.get("多人信息")
                if multi and isinstance(multi, list) and len(multi) > 0:
                    st.info(f"📋 检测到 {len(multi)} 条联系人记录，当前编辑第 1 条。完整列表请查看识别结果。")

                submit_ocr = st.form_submit_button("✅ 确认并创建客户+联系人", type="primary", use_container_width=True)

                if submit_ocr:
                    if not company.strip():
                        st.error("❌ 公司名称不能为空")
                    else:
                        from src.utils.session import add_customer as ocr_add_customer
                        from src.utils.session import add_contact as ocr_add_contact

                        cid = ocr_add_customer({
                            "公司名称": company.strip(),
                            "行业": "互联网/IT",
                            "员工规模": "51-200人",
                            "区域": "华东",
                            "状态": "意向客户",
                            "联系电话": phone,
                            "地址": address,
                        })

                        if name.strip():
                            ocr_add_contact({
                                "姓名": name.strip(),
                                "职位": title,
                                "所属客户ID": cid,
                                "电话": phone,
                                "邮箱": email,
                                "是否决策人": "总监" in title or "CTO" in title or "CEO" in title or "总经理" in title,
                            })

                        st.success(f"✅ 已创建客户「{company}」及联系人「{name}」")
                        st.balloons()
                        del st.session_state.ocr_result
                        st.rerun()

st.markdown("---")

# ═══════════════════════════════════════════════════════
# 搜索 + 筛选工具栏
# ═══════════════════════════════════════════════════════
tool_col1, tool_col2, tool_col3 = st.columns([3, 2, 1])

with tool_col1:
    search_term = st.text_input("🔍 搜索公司名称", placeholder="输入关键词...")

with tool_col2:
    all_industries = ["全部"] + sorted(customers_df["行业"].unique().tolist())
    industry_filter = st.selectbox("🏭 行业筛选", all_industries)

with tool_col3:
    all_statuses = ["全部"] + sorted(customers_df["状态"].unique().tolist())
    status_filter = st.selectbox("📌 状态筛选", all_statuses)

# ── 应用筛选 ──────────────────────────────────────────
filtered_df = customers_df.copy()
if search_term:
    filtered_df = filtered_df[filtered_df["公司名称"].str.contains(search_term, case=False)]
if industry_filter != "全部":
    filtered_df = filtered_df[filtered_df["行业"] == industry_filter]
if status_filter != "全部":
    filtered_df = filtered_df[filtered_df["状态"] == status_filter]

st.caption(f"共 {len(filtered_df)} 条结果（总计 {len(customers_df)} 家客户）")
st.markdown("---")

# ═══════════════════════════════════════════════════════
# 客户列表 + 详情面板（两栏布局）
# ═══════════════════════════════════════════════════════
list_col, detail_col = st.columns([1, 2])

with list_col:
    st.markdown("### 客户列表")

    # 使用 radio 实现单选
    customer_options = {}
    for _, row in filtered_df.iterrows():
        label = f"{row['公司名称']} ({row['行业']})"
        customer_options[label] = row["客户ID"]

    selected_label = st.radio(
        "选择客户查看详情",
        options=list(customer_options.keys()),
        label_visibility="collapsed",
        key="customer_select",
    )

    selected_customer_id = customer_options.get(selected_label) if selected_label else None

with detail_col:
    if selected_customer_id:
        from src.components.customer_card import render_customer_card, render_customer_detail_tabs

        customer = customers_df[customers_df["客户ID"] == selected_customer_id].iloc[0].to_dict()

        # ── 客户信息卡片 ──
        render_customer_card(customer)

        # ── AI 富化按钮 ──
        if "enrichment_data" not in st.session_state:
            st.session_state.enrichment_data = {}

        enrich_col1, enrich_col2 = st.columns([1, 3])

        with enrich_col1:
            already_enriched = selected_customer_id in st.session_state.enrichment_data
            if st.button(
                "✅ 已富化" if already_enriched else "✨ AI 一键富化",
                type="secondary",
                use_container_width=True,
                disabled=already_enriched,
                help="使用 DeepSeek AI 自动补全企业工商数据、融资信息、高管团队"
            ):
                with st.spinner("🤖 DeepSeek AI 正在查询企业数据库..."):
                    from src.ai.enrichment import enrich_company
                    enrichment = enrich_company(customer["公司名称"])
                    st.session_state.enrichment_data[selected_customer_id] = enrichment
                st.rerun()

        # ── 删除按钮 ──
        with enrich_col2:
            if st.button("🗑️ 删除此客户", type="secondary"):
                delete_customer(selected_customer_id)
                st.success(f"✅ 已删除客户：{customer['公司名称']}")
                st.rerun()

        # ── 富化结果展示 ──
        if selected_customer_id in st.session_state.enrichment_data:
            enriched = st.session_state.enrichment_data[selected_customer_id]
            st.markdown("---")
            st.markdown("### ✨ AI 富化结果")

            e_col1, e_col2 = st.columns(2)
            with e_col1:
                st.markdown("**🏢 工商信息**")
                st.markdown(f"- 公司全称：{enriched.get('公司全称', '-')}")
                st.markdown(f"- 成立日期：{enriched.get('成立日期', '-')}")
                st.markdown(f"- 注册资本：{enriched.get('注册资本', '-')}")
                st.markdown(f"- 员工规模：{enriched.get('员工规模', '-')}")
                st.markdown(f"- 行业：{enriched.get('所属行业', '-')}")

            with e_col2:
                st.markdown("**💰 融资与团队**")
                st.markdown(f"- 融资轮次：{enriched.get('融资轮次', '-')}")
                st.markdown(f"- 融资金额：{enriched.get('融资金额', '-')}")
                st.markdown(f"- 投资方：{enriched.get('投资方', '-')}")

                executives = enriched.get('高管团队', {})
                if executives:
                    st.markdown("- **高管团队**：")
                    for role, name in executives.items():
                        st.markdown(f"  - {role}：{name}")

            st.markdown(f"**📰 近期动态**：{' | '.join(enriched.get('近期动态', []))}")
            st.caption(f"数据来源：{enriched.get('数据来源', 'DeepSeek AI')}")

        # ── 🚀 NBA 下一步最佳行动推荐 ──
        st.markdown("---")
        st.markdown("### 🚀 AI 行动推荐")

        if st.button("🧠 生成 AI 行动建议", type="secondary", key=f"nba_{selected_customer_id}"):
            with st.spinner("🤖 DeepSeek AI 正在分析客户数据..."):
                from src.ai.nba import determine_lifecycle_stage, generate_nba, STAGE_LABELS
                stage = determine_lifecycle_stage(customer, activities_df, deals_df)
                nba = generate_nba(customer, stage, activities_df, deals_df)
                nba["lifecycle_stage"] = stage
                st.session_state.nba_data = st.session_state.get("nba_data", {})
                st.session_state.nba_data[selected_customer_id] = nba

        if st.session_state.get("nba_data", {}).get(selected_customer_id):
            nba = st.session_state.nba_data[selected_customer_id]
            from src.ai.nba import STAGE_LABELS

            nba_col1, nba_col2 = st.columns(2)
            with nba_col1:
                stage_label = STAGE_LABELS.get(nba.get("lifecycle_stage", ""), "未知")
                st.metric("生命周期阶段", stage_label)
                st.markdown(f"**🎯 推荐行动**：{nba.get('推荐行动', '')}")
                st.markdown(f"**📊 预计成功率**：{nba.get('预计转化率', '')}")
            with nba_col2:
                st.markdown(f"**💡 推荐理由**：{nba.get('推荐理由', '')}")
                st.markdown(f"**⚡ 优先级**：{nba.get('优先级', '')}")
                st.markdown(f"**⏰ 时间窗口**：{nba.get('建议时间窗口', '')}")
                if nba.get("话术建议"):
                    st.info(f"💬 {nba['话术建议']}")

        st.markdown("---")

        # ── 详情 Tab ──
        render_customer_detail_tabs(
            selected_customer_id, contacts_df, deals_df, activities_df, customers_df
        )

        # ── 🏥 关系健康度 Tab（计划一 Phase C Step 6）──
        st.markdown("---")
        st.markdown("### 🏥 关系健康度")
        from src.utils.session import get_meetings_for_customer
        from src.ai.relationship_health import analyze_customer_relationship, generate_ai_assessment

        customer_meetings = get_meetings_for_customer(selected_customer_id)

        if not customer_meetings:
            st.info("📭 暂未关联会议记录。前往 **AI 智能助手 → 会议纪要** 分析会议并关联本客户。")
        else:
            # 生成健康度报告
            report = analyze_customer_relationship(
                selected_customer_id,
                st.session_state.get("meeting_history", []),
                activities_df,
                deals_df,
                st.session_state.get("tickets_df"),
            )

            hcol1, hcol2, hcol3 = st.columns(3)
            with hcol1:
                score = report["健康度评分"]
                color = report["健康度颜色"]
                st.markdown(
                    f"<div style='text-align:center;padding:16px;border:2px solid {color};"
                    f"border-radius:12px;background:{color}10;'>"
                    f"<span style='font-size:12px;color:gray;'>健康度评分</span><br>"
                    f"<span style='font-size:48px;font-weight:bold;color:{color};'>{score}</span>"
                    f"<span style='font-size:14px;'>/100</span><br>"
                    f"<span style='font-size:16px;color:{color};'>{report['健康度图标']} {report['健康度等级']}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
            with hcol2:
                st.metric("趋势", report["趋势箭头"])
                st.metric("会议总数", f"{report['会议总数']} 次")
                st.metric("待办完成率", report["待办完成率"])
            with hcol3:
                st.markdown(f"**首次会议**：{report.get('首次会议日期', '-')}")
                st.markdown(f"**最近会议**：{report.get('最近会议日期', '-')}")

                risk_signals = report.get("风险信号", [])
                if risk_signals:
                    for sig in risk_signals:
                        st.warning(sig)

            # 评分明细
            with st.expander("📊 评分明细", expanded=False):
                for dim, detail in report.get("评分明细", {}).items():
                    cols = st.columns([2, 1, 4])
                    with cols[0]:
                        st.markdown(f"**{dim}**")
                    with cols[1]:
                        st.markdown(f"**{detail['得分']}**/{detail['满分']}")
                    with cols[2]:
                        st.caption(detail["说明"])
                    st.progress(detail["百分比"] / 100)

            # 情绪走势图（需要 ≥2 次会议）
            sentiment_data = report.get("情绪走势", [])
            if len(sentiment_data) >= 2:
                st.markdown("#### 📈 情绪走势")
                import plotly.express as px
                sentiment_scores = {"积极": 3, "中性": 2, "消极": 1, "未知": 0}
                chart_data = pd.DataFrame([
                    {"日期": x["日期"], "情绪分数": sentiment_scores.get(x["情绪"], 0),
                     "情绪": x["情绪"]}
                    for x in sentiment_data
                ])
                fig = px.line(
                    chart_data, x="日期", y="情绪分数",
                    markers=True, color_discrete_sequence=["#4285f4"],
                )
                fig.update_layout(height=250, margin=dict(l=0, r=0, t=10, b=0))
                fig.update_yaxes(range=[0, 4], tickvals=[1, 2, 3], ticktext=["消极", "中性", "积极"])
                st.plotly_chart(fig, use_container_width=True)

            # 痛点演变
            pain = report.get("痛点演变", {})
            if pain.get("已解决") or pain.get("新增") or pain.get("持续"):
                st.markdown("#### 🔄 痛点演变")
                pc1, pc2, pc3 = st.columns(3)
                with pc1:
                    st.markdown(f"✅ 已解决：{len(pain.get('已解决', []))}")
                    for p in pain.get("已解决", []):
                        st.caption(f"  ~{p}~")
                with pc2:
                    st.markdown(f"🆕 新增：{len(pain.get('新增', []))}")
                    for p in pain.get("新增", []):
                        st.caption(f"  + {p}")
                with pc3:
                    st.markdown(f"🔄 持续：{len(pain.get('持续', []))}")
                    for p in pain.get("持续", []):
                        st.caption(f"  • {p}")

            # 竞品追踪
            comps = report.get("竞品追踪", [])
            if comps:
                st.markdown("#### ⚔️ 竞品追踪")
                for comp in comps:
                    st.markdown(
                        f"- **{comp['竞品名称']}**：提及{comp['提及次数']}次 "
                        f"（{comp['首次提及']} ~ {comp['最近提及']}）"
                    )

            # AI 综合评语
            # 初始化 AI 评估缓存
            if "ai_health_assessments" not in st.session_state:
                st.session_state.ai_health_assessments = {}

            h_ai_col1, h_ai_col2 = st.columns([1, 3])
            with h_ai_col1:
                if st.button("🤖 AI 综合评语", key=f"cust_health_ai_{selected_customer_id}", type="secondary"):
                    with st.spinner("🤖 DeepSeek AI 正在分析..."):
                        ai_result = generate_ai_assessment(report)
                        st.session_state.ai_health_assessments[selected_customer_id] = ai_result
                        st.rerun()
            with h_ai_col2:
                cached = st.session_state.ai_health_assessments.get(selected_customer_id, {})
                if cached.get("综合评语"):
                    st.success(cached["综合评语"])
                    if cached.get("关键发现"):
                        for finding in cached["关键发现"]:
                            st.markdown(f"🔍 {finding}")
                    if cached.get("建议行动"):
                        st.info(f"💡 {cached['建议行动']}")

            # 历史会议列表
            with st.expander(f"📋 历史会议列表（{len(customer_meetings)} 次）", expanded=False):
                for m in customer_meetings:
                    analysis = m.get("分析结果", {})
                    sentiment = analysis.get("整体情绪", "未分析") if analysis else "未分析"
                    emoji_map = {"积极": "👍", "中性": "😐", "消极": "👎", "未分析": "❓"}
                    st.markdown(
                        f"**{m.get('日期', '')}** {emoji_map.get(sentiment, '❓')} "
                        f"_{sentiment}_ — {m.get('标题', m.get('会议ID', ''))}"
                    )
                    if analysis and analysis.get("会议摘要"):
                        st.caption(f"📝 {analysis['会议摘要'][:150]}...")
                    st.divider()

        # ── 📧 AI 外呼草稿 ──
        st.markdown("---")
        st.markdown("### 📧 AI 外呼草稿")

        from src.ai.outreach import generate_outreach, OUTREACH_TYPES, get_outreach_type_options

        # 初始化缓存
        if "outreach_drafts" not in st.session_state:
            st.session_state.outreach_drafts = {}

        # 获取该客户的联系人列表
        customer_contacts = contacts_df[contacts_df["所属客户ID"] == selected_customer_id]

        with st.expander("📧 AI 外呼草稿", expanded=False):
            out_col1, out_col2, out_col3 = st.columns([2, 2, 1])

            with out_col1:
                # 场景选择
                type_options = get_outreach_type_options()
                type_values = [opt[0] for opt in type_options]
                selected_type_idx = st.selectbox(
                    "📋 沟通场景",
                    range(len(type_values)),
                    format_func=lambda i: f"{type_options[i][1]} — {type_options[i][2]}",
                    key="outreach_type_select",
                )
                selected_type = type_values[selected_type_idx]

            with out_col2:
                # 联系人选择
                if len(customer_contacts) > 0:
                    contact_options = []
                    for _, ct in customer_contacts.iterrows():
                        dm_flag = "⭐" if ct.get("是否决策人") else ""
                        contact_options.append({
                            "label": f"{ct['姓名']} · {ct['职位']} {dm_flag}",
                            "data": ct.to_dict(),
                        })
                    selected_contact_idx = st.selectbox(
                        "👤 目标联系人",
                        range(len(contact_options)),
                        format_func=lambda i: contact_options[i]["label"],
                        key="outreach_contact_select",
                    )
                    selected_contact = contact_options[selected_contact_idx]["data"]
                else:
                    st.caption("⚠️ 该客户暂无联系人")
                    selected_contact = {"姓名": "负责人", "职位": "", "是否决策人": False}

            with out_col3:
                st.write("")  # 对齐用
                st.write("")
                generate_btn = st.button(
                    "🤖 生成草稿",
                    type="primary",
                    use_container_width=True,
                    key=f"gen_outreach_{selected_customer_id}_{selected_type}",
                )

            if generate_btn:
                # 检查 AI 开关
                if not st.session_state.get("ai_enabled", {}).get("outreach", True):
                    st.warning("📧 外呼草稿功能已在演示控制面板中禁用")
                else:
                    with st.spinner(f"🤖 DeepSeek AI 正在撰写{OUTREACH_TYPES[selected_type]['label']}草稿..."):
                        # 收集健康度摘要
                        health_summary = None
                        if customer_meetings:
                            try:
                                health_summary = {
                                    "health_score": report.get("健康度评分", "N/A"),
                                    "health_level": report.get("健康度等级", "N/A"),
                                    "trend": report.get("趋势箭头", "N/A"),
                                    "risk_signals": report.get("风险信号", []),
                                }
                            except Exception:
                                pass

                        draft = generate_outreach(
                            customer,
                            selected_contact,
                            deals_df,
                            activities_df,
                            outreach_type=selected_type,
                            health_summary=health_summary,
                        )
                        # 缓存：按 客户ID → {outreach_type: draft}
                        if selected_customer_id not in st.session_state.outreach_drafts:
                            st.session_state.outreach_drafts[selected_customer_id] = {}
                        st.session_state.outreach_drafts[selected_customer_id][selected_type] = draft
                        st.rerun()

            # 展示已缓存的草稿
            cached_drafts = st.session_state.outreach_drafts.get(selected_customer_id, {})
            if selected_type in cached_drafts:
                draft = cached_drafts[selected_type]
                st.markdown("---")

                # 降级标记
                if draft.get("_fallback"):
                    st.caption("⚠️ 离线模式 · 使用预置模板")

                # 主题行
                st.markdown(f"**📌 主题行**：{draft.get('主题行', '')}")

                # 正文
                st.text_area(
                    "📝 正文",
                    value=draft.get("正文", ""),
                    height=200,
                    key=f"outreach_body_{selected_customer_id}_{selected_type}",
                    label_visibility="collapsed",
                )

                # 底部信息行
                meta_col1, meta_col2, meta_col3 = st.columns(3)
                with meta_col1:
                    st.markdown(f"**🎭 语气风格**：{draft.get('语气风格', '')}")
                with meta_col2:
                    st.markdown(f"**📢 行动号召**：{draft.get('行动号召', '')}")
                with meta_col3:
                    # 一键复制按钮（使用 st.code 自带复制功能）
                    st.caption("👆 正文区域支持选中复制")

                # 关键卖点
                selling_points = draft.get("关键卖点", [])
                if selling_points:
                    st.markdown("**💎 关键卖点**")
                    point_cols = st.columns(len(selling_points))
                    for i, point in enumerate(selling_points):
                        with point_cols[i]:
                            st.info(f"**{point}**")

                # 个性化说明
                if draft.get("个性化要点"):
                    st.caption(f"💡 {draft['个性化要点']}")

        # ── 🌱 AI 培育策略 ──
        from src.ai.nurture import (
            generate_nurture_plan,
            is_eligible_for_nurture,
            get_nurture_stage_badge,
            get_channel_icon,
        )

        if is_eligible_for_nurture(customer):
            st.markdown("---")
            st.markdown("### 🌱 AI 培育策略")

            # 初始化缓存
            if "nurture_plans" not in st.session_state:
                st.session_state.nurture_plans = {}

            with st.expander("🌱 AI 培育策略", expanded=False):
                if st.button(
                    "🤖 生成培育计划",
                    type="primary",
                    key=f"gen_nurture_{selected_customer_id}",
                ):
                    # 检查 AI 开关
                    if not st.session_state.get("ai_enabled", {}).get("nurture", True):
                        st.warning("🌱 培育策略功能已在演示控制面板中禁用")
                    else:
                        with st.spinner("🤖 DeepSeek AI 正在设计培育策略..."):
                            plan = generate_nurture_plan(
                                customer,
                                contacts_df,
                                deals_df,
                                activities_df,
                                meeting_history=st.session_state.get("meeting_history"),
                            )
                            st.session_state.nurture_plans[selected_customer_id] = plan
                            st.rerun()

                # 展示已缓存的培育计划
                if selected_customer_id in st.session_state.nurture_plans:
                    plan = st.session_state.nurture_plans[selected_customer_id]

                    # 降级标记
                    if plan.get("_fallback"):
                        st.caption("⚠️ 离线模式 · 使用预置模板")

                    # 阶段评估
                    stage = plan.get("当前阶段评估", "未知")
                    stage_color, stage_icon = get_nurture_stage_badge(stage)
                    st.markdown(
                        f"**{stage_icon} 当前阶段**：<span style='color:{stage_color};font-weight:bold;'>{stage}</span>"
                        f" — {plan.get('阶段判断依据', '')}",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"**⏱️ 培育总时长**：{plan.get('培育总时长', '')}")

                    # 风险提示
                    if plan.get("风险提示"):
                        st.warning(f"⚠️ {plan['风险提示']}")

                    st.markdown("---")

                    # 培育步骤时间轴
                    steps = plan.get("培育步骤", [])
                    if steps:
                        st.markdown("#### 📅 培育步骤")
                        for i, step in enumerate(steps):
                            channel_icon = get_channel_icon(step.get("触达渠道", ""))
                            with st.container():
                                sc1, sc2 = st.columns([1, 10])
                                with sc1:
                                    st.markdown(
                                        f"<div style='text-align:center;padding:8px 0;font-size:24px;'>"
                                        f"第<br>{step.get('周次', i+1)}<br>周</div>",
                                        unsafe_allow_html=True,
                                    )
                                with sc2:
                                    st.markdown(
                                        f"**🎯 {step.get('目标', '')}** | "
                                        f"{channel_icon} {step.get('触达渠道', '')}"
                                    )
                                    st.markdown(f"📄 {step.get('内容主题', '')}")
                                    st.caption(f"💡 {step.get('具体建议', '')}")
                                st.markdown("---")

                    # 转销售信号
                    signals = plan.get("转销售信号", [])
                    if signals:
                        st.markdown("#### 🚦 转销售信号")
                        for sig in signals:
                            st.markdown(f"- 🔔 {sig}")

                    # 底部信息
                    footer_col1, footer_col2 = st.columns(2)
                    with footer_col1:
                        st.metric("预期转化率提升", plan.get("预期转化率提升", "N/A"))
                    with footer_col2:
                        if plan.get("注意事项"):
                            st.info(f"📌 {plan['注意事项']}")

    else:
        st.info("👈 请从左侧列表选择一个客户以查看详情")
        st.markdown("""
        ### 功能说明
        - **搜索筛选**：按公司名称、行业、状态快速定位客户
        - **详情面板**：查看客户基本信息、联系人、商机、沟通记录
        - **AI 富化**：一键补全企业工商数据（阶段三开放）
        - **新增客户**：通过侧边栏表单添加新客户
        """)

# ═══════════════════════════════════════════════════════
# 侧边栏 — 新增客户表单
# ═══════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ➕ 新增客户")
    st.markdown("---")

    with st.form("add_customer_form", clear_on_submit=True):
        new_name = st.text_input("🏢 公司名称 *", placeholder="请输入公司名称")
        new_industry = st.selectbox("🏭 行业", ["互联网/IT", "金融", "制造业", "零售/电商", "医疗健康", "教育", "房地产", "物流", "能源", "消费品"])
        new_scale = st.selectbox("👥 员工规模", ["1-50人", "51-200人", "201-500人", "501-1000人", "1000人以上"])
        new_region = st.selectbox("🗺️ 区域", ["华东", "华南", "华北", "华中", "西南", "西北", "东北"])
        new_status = st.selectbox("📌 状态", ["潜在客户", "意向客户", "合作中", "已签约", "流失"])
        new_phone = st.text_input("📞 联系电话", placeholder="选填")
        new_website = st.text_input("🌐 官网", placeholder="选填")
        new_note = st.text_area("📝 备注", placeholder="选填")

        submitted = st.form_submit_button("✅ 确认新增", type="primary", use_container_width=True)

        if submitted:
            if not new_name.strip():
                st.error("❌ 公司名称不能为空")
            else:
                add_customer({
                    "公司名称": new_name.strip(),
                    "行业": new_industry,
                    "员工规模": new_scale,
                    "区域": new_region,
                    "状态": new_status,
                    "联系电话": new_phone,
                    "官网": new_website,
                    "备注": new_note,
                })
                st.success(f"✅ 已新增客户：{new_name.strip()}")
                st.rerun()

    st.markdown("---")
    st.caption(f"📊 当前共 {len(customers_df)} 家客户")
