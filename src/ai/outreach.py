"""
AI 外呼草稿生成 — Outreach Draft Generator 📧 🤖
根据客户画像、历史互动、商机阶段，一键生成个性化邮件/话术草稿
支持 6 种沟通场景，由 DeepSeek API 驱动
"""

from src.ai.deepseek_client import call_deepseek_json

# ── 场景定义 ──────────────────────────────────────────

OUTREACH_TYPES = {
    "cold_outreach": {
        "label": "初次触达",
        "icon": "🆕",
        "desc": "第一次联系潜在客户，建立初步认知",
    },
    "follow_up": {
        "label": "跟进推动",
        "icon": "📌",
        "desc": "已接触但未推进，需要再次触达",
    },
    "proposal_intro": {
        "label": "方案介绍",
        "icon": "📊",
        "desc": "发送方案/报价前的铺垫沟通",
    },
    "objection_response": {
        "label": "异议处理",
        "icon": "🛡️",
        "desc": "客户提出异议后的应对话术",
    },
    "meeting_invite": {
        "label": "会议邀约",
        "icon": "📅",
        "desc": "邀约产品演示、技术交流或商务谈判",
    },
    "holiday_greeting": {
        "label": "节日问候",
        "icon": "🎉",
        "desc": "节日或客户纪念日的关怀问候",
    },
}

# ── System Prompt ─────────────────────────────────────

OUTREACH_SYSTEM_PROMPT = """你是一位资深 B2B 销售文案专家，擅长为不同行业和场景撰写高转化率的邮件和沟通话术。

你需要根据提供的客户信息和沟通场景，生成一份个性化的外呼草稿。草稿应当：
1. **精准**：引用客户的具体信息（行业、规模、历史互动等），体现做了功课
2. **简洁**：正文控制在 150-300 字，段落分明，便于快速阅读
3. **有行动号召**：明确告诉客户下一步做什么
4. **语气得体**：根据场景和客户关系选择恰当的语气（正式/友好/紧迫）
5. **价值导向**：始终围绕"能为客户带来什么价值"展开

请以 JSON 格式输出：
{
  "主题行": "邮件/消息的主题行（15字以内，吸引眼球但不标题党）",
  "正文": "完整的邮件或话术正文（150-300字，自然分段，可用换行符\\n）",
  "关键卖点": ["卖点1（10字以内）", "卖点2", "卖点3"],
  "语气风格": "正式专业 / 轻松友好 / 紧迫推动 / 温暖关怀",
  "行动号召": "明确的下一步行动（20字以内）",
  "个性化要点": "简要说明这封草稿的个性化策略（30字以内）"
}

确保 JSON 合法有效，正文中的双引号使用中文引号「」替代。"""

# ── 各场景的语气指引 ──────────────────────────────────

_SCENE_TONE_GUIDE = {
    "cold_outreach": "语气应正式专业但不失亲切。开场需简单自我介绍，快速点明价值主张，避免过度推销。",
    "follow_up": "语气应温和但有力。提及上次互动内容以示关注，给出新的信息或理由推动对话，避免显得催促。",
    "proposal_intro": "语气应专业自信。突出差异化优势和对客户痛点的理解，铺垫即将发送的方案，建立期待感。",
    "objection_response": "语气应先共情后理性。先认可客户的顾虑，再以事实和数据回应，提供替代方案，避免争论。",
    "meeting_invite": "语气应热情而简洁。说明会议价值，给出灵活的时间选项，让客户感到被重视。",
    "holiday_greeting": "语气应温暖真诚。以节日祝福为主，软性提及合作关系，维护关系而非推销，避免过于商业化。",
}

# ── 各场景的默认模板（API 降级用） ────────────────────

_FALLBACK_TEMPLATES = {
    "cold_outreach": {
        "主题行": "关于贵司{{行业}}业务效率提升的探讨",
        "正文": "{{联系人姓名}}{{职位}}，您好！\n\n我是{{销售代表}}，关注到贵司在{{行业}}领域的出色表现。\n\n我们的解决方案已帮助多家{{行业}}企业实现关键业务指标的显著提升。不知本周是否有机会安排一次简短的交流，探讨我们能为贵司带来的价值？\n\n期待您的回复。",
        "关键卖点": ["行业标杆案例丰富", "定制化解决方案", "免费咨询评估"],
        "语气风格": "正式专业",
        "行动号召": "安排一次15分钟的电话交流",
        "个性化要点": "基于行业背景的初次触达模板",
    },
    "follow_up": {
        "主题行": "关于上次沟通的跟进 — {{公司名称}}",
        "正文": "{{联系人姓名}}{{职位}}，您好！\n\n继上次沟通后，我整理了一些与贵司需求更匹配的解决方案和客户案例，想与您分享。\n\n如果您方便，我们可以约一个时间详细聊聊。期待听到您的想法。\n\n祝工作顺利！",
        "关键卖点": ["针对性解决方案", "同行业参考案例", "灵活的合作模式"],
        "语气风格": "轻松友好",
        "行动号召": "约时间深入沟通方案细节",
        "个性化要点": "引用上次互动，温和推动进程",
    },
    "proposal_intro": {
        "主题行": "【{{公司名称}}】定制化解决方案概要",
        "正文": "{{联系人姓名}}{{职位}}，您好！\n\n根据我们前期的沟通和对贵司需求的深入理解，我们为贵司定制了一套解决方案。\n\n核心亮点包括：针对{{行业}}痛点的专项功能、灵活的实施计划和有竞争力的商务条款。\n\n详细方案书将于近日发送给您。在此之前，如有任何问题，随时联系我。",
        "关键卖点": ["定制化方案", "行业痛点精准匹配", "灵活商务条款"],
        "语气风格": "正式专业",
        "行动号召": "确认接收方案并预约反馈会议",
        "个性化要点": "方案发送前的预期管理模板",
    },
    "objection_response": {
        "主题行": "关于您关注的{{问题}} — 我们的思考",
        "正文": "{{联系人姓名}}{{职位}}，感谢您坦诚的反馈。\n\n关于您提到的顾虑，我完全理解。以下是我们的一些思考和应对方案：\n\n1. 针对您关注的问题，我们已有成熟的解决路径\n2. 多家与贵司规模相似的客户已成功落地\n3. 我们可以提供试用期来验证效果\n\n期待与您进一步探讨，找到最合适的合作方式。",
        "关键卖点": ["成熟解决方案", "同规模客户验证", "试用期降低风险"],
        "语气风格": "正式专业",
        "行动号召": "安排一次专题沟通解决疑虑",
        "个性化要点": "先共情后理性，用事实回应异议",
    },
    "meeting_invite": {
        "主题行": "邀请您参加{{主题}}专题交流",
        "正文": "{{联系人姓名}}{{职位}}，您好！\n\n我们计划举办一场关于{{主题}}的专题交流，届时将分享行业洞察和最佳实践。\n\n鉴于贵司在该领域的关注，我们非常希望邀请您参加。\n\n时间方面，{{时间选项A}}和{{时间选项B}}均可，不知哪个更适合您？",
        "关键卖点": ["行业洞察分享", "最佳实践交流", "灵活时间安排"],
        "语气风格": "热情简洁",
        "行动号召": "确认参会时间",
        "个性化要点": "以知识分享为切入点邀请参会",
    },
    "holiday_greeting": {
        "主题行": "{{节日}}快乐 — {{公司名称}}祝您节日愉快",
        "正文": "{{联系人姓名}}{{职位}}，您好！\n\n值此{{节日}}之际，谨代表{{公司名称}}团队向您致以最诚挚的祝福！\n\n感谢您一直以来的信任与支持，期待新的一年/季度我们继续携手前行，共创佳绩。\n\n祝您和您的团队节日快乐，万事如意！",
        "关键卖点": ["感恩合作", "关系维护", "未来展望"],
        "语气风格": "温暖关怀",
        "行动号召": "保持联系，期待继续合作",
        "个性化要点": "节日契机维护关系，不做推销",
    },
}


# ═══════════════════════════════════════════════════════
# 核心生成函数
# ═══════════════════════════════════════════════════════

def generate_outreach(
    customer: dict,
    contact: dict,
    deals_df,
    activities_df,
    outreach_type: str = "cold_outreach",
    health_summary: dict = None,
) -> dict:
    """
    调用 DeepSeek API 生成个性化外呼草稿。

    Args:
        customer: 客户信息 dict（来自 customers_df 的一行）
        contact: 目标联系人 dict（来自 contacts_df 的一行）
        deals_df: 商机 DataFrame
        activities_df: 活动 DataFrame
        outreach_type: 场景类型，见 OUTREACH_TYPES.keys()
        health_summary: 关系健康度摘要 dict（可选，来自 relationship_health）

    Returns:
        {
            "主题行": str,
            "正文": str,
            "关键卖点": [str, ...],
            "语气风格": str,
            "行动号召": str,
            "个性化要点": str,
        }
    """
    # ── 1. 构建上下文 ──────────────────────────────────
    customer_id = customer.get("客户ID", "")

    # 客户基础信息
    context_parts = [
        f"【客户信息】",
        f"公司名称：{customer.get('公司名称', '未知')}",
        f"行业：{customer.get('行业', '未知')}",
        f"员工规模：{customer.get('员工规模', '未知')}",
        f"区域：{customer.get('区域', '未知')}",
        f"客户状态：{customer.get('状态', '未知')}",
        f"创建日期：{customer.get('创建日期', '未知')}",
        f"最后跟进：{customer.get('最后跟进', '未知')}",
    ]

    # 联系人信息
    context_parts.append(f"\n【目标联系人】")
    context_parts.append(f"姓名：{contact.get('姓名', '未知')}")
    context_parts.append(f"职位：{contact.get('职位', '未知')}")
    context_parts.append(f"是否决策人：{'是' if contact.get('是否决策人') else '否'}")

    # 关联商机
    if deals_df is not None:
        customer_deals = deals_df[deals_df["关联客户ID"] == customer_id]
        if len(customer_deals) > 0:
            context_parts.append(f"\n【关联商机】（共 {len(customer_deals)} 条）")
            for _, deal in customer_deals.iterrows():
                context_parts.append(
                    f"- {deal.get('商机名称', '')}：金额 ¥{deal.get('金额', 0):,.0f}，"
                    f"阶段「{deal.get('阶段', '')}」，成交概率 {deal.get('成交概率', 0)}%"
                )

    # 最近活动
    if activities_df is not None:
        recent = activities_df[activities_df["关联客户ID"] == customer_id].head(5)
        if len(recent) > 0:
            context_parts.append(f"\n【最近活动】（最近 5 条）")
            for _, act in recent.iterrows():
                context_parts.append(
                    f"- [{act.get('类型', '')}] {act.get('日期', '')}: {act.get('摘要', '')}"
                )

    # 健康度摘要
    if health_summary:
        context_parts.append(f"\n【关系健康度】")
        context_parts.append(f"评分：{health_summary.get('health_score', 'N/A')}/100")
        context_parts.append(f"等级：{health_summary.get('health_level', 'N/A')}")
        context_parts.append(f"趋势：{health_summary.get('trend', 'N/A')}")
        risk_signals = health_summary.get("risk_signals", [])
        if risk_signals:
            context_parts.append(f"风险信号：{'；'.join(risk_signals)}")

    context = "\n".join(context_parts)

    # ── 2. 场景说明 ────────────────────────────────────
    type_info = OUTREACH_TYPES.get(outreach_type, OUTREACH_TYPES["cold_outreach"])
    tone_guide = _SCENE_TONE_GUIDE.get(outreach_type, "")

    scenario_desc = f"""
【沟通场景】{type_info['icon']} {type_info['label']} — {type_info['desc']}
【语气指引】{tone_guide}

请根据以上场景和客户信息，生成一封个性化的外呼草稿。"""

    # ── 3. 调用 API ────────────────────────────────────
    try:
        result = call_deepseek_json(
            prompt=f"{context}\n\n{scenario_desc}",
            system_prompt=OUTREACH_SYSTEM_PROMPT,
            temperature=0.3,
            max_tokens=1024,
        )
        return _normalize_outreach(result, outreach_type)
    except Exception:
        # API 不可用时使用降级模板
        return _build_fallback(customer, contact, outreach_type)


def _normalize_outreach(raw: dict, outreach_type: str) -> dict:
    """对 API 返回结果做兜底规范化"""
    defaults = {
        "主题行": "关于合作的沟通",
        "正文": "尊敬的客户，您好！\n\n感谢您的关注，期待与您进一步交流。\n\n如有任何问题，请随时联系我。\n\n祝工作顺利！",
        "关键卖点": ["专业服务", "丰富经验", "客户至上"],
        "语气风格": "正式专业",
        "行动号召": "期待您的回复",
        "个性化要点": "基于客户信息的个性化沟通",
    }

    for k, v in defaults.items():
        if k not in raw or raw[k] is None or (isinstance(raw[k], str) and raw[k].strip() == ""):
            raw[k] = v

    # 确保关键卖点是列表
    if not isinstance(raw.get("关键卖点"), list):
        raw["关键卖点"] = [str(raw["关键卖点"])]

    # 添加场景信息
    type_info = OUTREACH_TYPES.get(outreach_type, {})
    raw["_场景"] = type_info.get("label", "未知")
    raw["_场景图标"] = type_info.get("icon", "📧")
    raw["_类型"] = outreach_type

    return raw


def _build_fallback(customer: dict, contact: dict, outreach_type: str) -> dict:
    """
    构建降级模板（API 不可用时使用）。
    用客户和联系人的真实信息替换模板中的占位符。
    """
    template = _FALLBACK_TEMPLATES.get(outreach_type, _FALLBACK_TEMPLATES["cold_outreach"])

    # 准备替换变量
    company_name = customer.get("公司名称", "贵司")
    industry = customer.get("行业", "相关")
    contact_name = contact.get("姓名", "负责人")
    contact_title = contact.get("职位", "")
    region = customer.get("区域", "")

    # 销售代表取固定值（演示系统无登录用户）
    sales_rep = "张伟"

    # 执行替换
    replacements = {
        "{{公司名称}}": company_name,
        "{{行业}}": industry,
        "{{联系人姓名}}": contact_name,
        "{{联系人职位}}": f" {contact_title}" if contact_title else "",
        "{{职位}}": contact_title,
        "{{区域}}": region,
        "{{销售代表}}": sales_rep,
        "{{问题}}": "相关问题",
        "{{主题}}": f"{industry}数字化升级",
        "{{时间选项A}}": "本周四下午",
        "{{时间选项B}}": "本周五上午",
        "{{节日}}": "佳节",
    }

    def _replace_str(s: str) -> str:
        for ph, rp in replacements.items():
            s = s.replace(ph, rp)
        return s

    result = {}
    for key, value in template.items():
        if isinstance(value, str):
            result[key] = _replace_str(value)
        elif isinstance(value, list):
            result[key] = [_replace_str(item) if isinstance(item, str) else item for item in value]
        else:
            result[key] = value

    # 添加降级标记和场景信息
    type_info = OUTREACH_TYPES.get(outreach_type, {})
    result["个性化要点"] = "(⚠️ 离线模式 · 使用预置模板)"
    result["_场景"] = type_info.get("label", "未知")
    result["_场景图标"] = type_info.get("icon", "📧")
    result["_类型"] = outreach_type
    result["_fallback"] = True

    return result


# ═══════════════════════════════════════════════════════
# 便捷函数
# ═══════════════════════════════════════════════════════

def get_outreach_type_options() -> list[tuple[str, str, str]]:
    """
    返回外呼场景选项列表，供 UI 下拉框使用。

    Returns:
        [(value, label, icon), ...]
    """
    return [
        (key, f"{info['icon']} {info['label']}", info['desc'])
        for key, info in OUTREACH_TYPES.items()
    ]


def get_outreach_label(outreach_type: str) -> str:
    """根据 outreach_type 返回带图标的标签"""
    info = OUTREACH_TYPES.get(outreach_type)
    if info:
        return f"{info['icon']} {info['label']}"
    return outreach_type
