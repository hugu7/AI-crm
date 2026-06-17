"""
AI 培育策略建议 — Nurture Strategy Generator 🌱 🤖
为潜在客户自动生成分阶段培育计划，由 DeepSeek API 驱动
包含时间轴步骤、内容主题、触达渠道、转销售信号
"""

from datetime import datetime
from src.ai.deepseek_client import call_deepseek_json

# ── 适用状态 ──────────────────────────────────────────

NURTURE_ELIGIBLE_STATUSES = {"潜在客户", "意向客户"}


def is_eligible_for_nurture(customer: dict) -> bool:
    """判断客户是否适用于培育策略（仅潜在客户和意向客户）"""
    status = customer.get("状态", "")
    return status in NURTURE_ELIGIBLE_STATUSES


# ── 行业采购周期参考 ──────────────────────────────────

_INDUSTRY_BUYING_CYCLE = {
    "互联网/IT": "2-6 周，决策快，技术评估为主",
    "金融": "8-16 周，合规审查严格，多层级审批",
    "制造业": "6-12 周，关注 ROI 和实施周期",
    "零售/电商": "3-8 周，关注峰值承载能力和数据打通",
    "医疗健康": "12-24 周，法规合规为重，验证周期长",
    "教育": "4-10 周，学期制节奏，预算集中释放",
    "房地产": "4-8 周，项目制决策，关注回款周期",
    "物流": "4-8 周，效率提升诉求明确",
    "能源": "12-20 周，安全合规优先，长周期评估",
    "消费品": "3-6 周，市场反应速度快，关注渠道赋能",
}

# ── System Prompt ─────────────────────────────────────

NURTURE_SYSTEM_PROMPT = """你是一位 B2B 营销自动化策略顾问，专精于为不同行业的潜在客户设计分阶段培育计划。

你需要根据客户画像，设计一套切实可行的培育策略。遵循以下原则：
1. **阶段适配**：准确判断客户当前所处的购买阶段（认知/兴趣/评估/决策），并以此为基础设计后续步骤
2. **行业洞察**：结合该行业的典型采购周期和决策特点
3. **节奏合理**：每周 1-2 个触达点，避免过于频繁或稀疏
4. **内容有价值**：每步提供对客户有实际帮助的内容（白皮书、案例、ROI 测算等），而非纯推销
5. **信号明确**：清楚定义何时应从「培育」转为「销售跟进」

请以 JSON 格式输出：
{
  "当前阶段评估": "认知阶段 / 兴趣阶段 / 评估阶段 / 决策阶段",
  "阶段判断依据": "简要说明为什么判断客户处于该阶段（40字以内）",
  "培育总时长": "预估需要的总周期，如：4-6周",
  "培育步骤": [
    {
      "周次": 1,
      "目标": "本周的培育目标（10字以内）",
      "内容主题": "具体发送什么内容或做什么动作（20字以内）",
      "触达渠道": "邮件 / 微信 / 电话 / 会议 / 混合",
      "具体建议": "执行细节建议（40字以内）"
    }
  ],
  "转销售信号": ["信号1", "信号2", "信号3"],
  "预期转化率提升": "预估可提升的转化率，如：+15%",
  "风险提示": "培育过程中需要注意的风险（30字以内）",
  "注意事项": "执行培育计划的关键注意事项（40字以内）"
}

培育步骤一般 3-5 步，确保 JSON 合法有效，正文中的双引号使用中文引号「」替代。"""

# ── 降级模板 ──────────────────────────────────────────

_FALLBACK_NURTURE_PLANS = {
    "潜在客户": {
        "当前阶段评估": "认知阶段",
        "阶段判断依据": "客户尚未有明确互动，需要先建立产品认知和信任",
        "培育总时长": "4-6 周",
        "培育步骤": [
            {
                "周次": 1,
                "目标": "建立初步认知",
                "内容主题": "行业趋势报告 + 公司简介",
                "触达渠道": "邮件",
                "具体建议": "发送行业白皮书，展示专业度，邮件末尾提供免费咨询入口",
            },
            {
                "周次": 2,
                "目标": "激发兴趣",
                "内容主题": "同行业客户案例分享",
                "触达渠道": "微信",
                "具体建议": "微信发送同规模客户的成功案例，强调可量化的收益提升数据",
            },
            {
                "周次": 3,
                "目标": "推动评估",
                "内容主题": "定制化 ROI 测算 + Demo 邀请",
                "触达渠道": "电话+邮件",
                "具体建议": "电话简短沟通了解痛点，邮件发送 ROI 测算模板和 Demo 链接",
            },
            {
                "周次": 4,
                "目标": "促进决策",
                "内容主题": "限时优惠 + 决策人专场演示",
                "触达渠道": "会议邀约",
                "具体建议": "邀请关键决策人参加深度演示，提供试用或 POC 方案",
            },
        ],
        "转销售信号": [
            "客户主动询问价格或合同条款",
            "决策人参与沟通或会议",
            "客户要求提供正式报价或方案书",
            "客户询问实施周期和技术细节",
        ],
        "预期转化率提升": "+15%",
        "风险提示": "需注意竞品动向，保持培育节奏避免被抢先",
        "注意事项": "该客户处于早期阶段，避免过早报价；先建立信任和专业形象",
    },
    "意向客户": {
        "当前阶段评估": "评估阶段",
        "阶段判断依据": "客户已有一定互动基础，正在评估方案，需要加速推进",
        "培育总时长": "2-4 周",
        "培育步骤": [
            {
                "周次": 1,
                "目标": "深化方案认知",
                "内容主题": "定制化解决方案书 + 差异化对比",
                "触达渠道": "邮件+电话",
                "具体建议": "发送针对性方案，电话跟进了解反馈，突出差异化优势",
            },
            {
                "周次": 2,
                "目标": "消除顾虑",
                "内容主题": "FAQ 答疑 + 客户证言视频",
                "触达渠道": "微信+会议",
                "具体建议": "收集并回应客户疑虑，安排现有客户证言分享或参考拜访",
            },
            {
                "周次": 3,
                "目标": "推动签约",
                "内容主题": "商务条款确认 + 实施计划",
                "触达渠道": "会议+邮件",
                "具体建议": "提交正式商务条款和实施时间表，明确签约后的支持安排",
            },
        ],
        "转销售信号": [
            "客户确认商务条款无异议",
            "客户要求起草合同",
            "客户内部立项或预算审批通过",
        ],
        "预期转化率提升": "+25%",
        "风险提示": "意向客户竞争激烈，需快速响应避免流失",
        "注意事项": "保持高频沟通但不骚扰；每次触达后 24 小时内跟进反馈",
    },
}

# ── 行业关键词映射（用于行业→采购周期） ──────────────

def _get_industry_cycle(industry: str) -> str:
    """根据行业名获取采购周期描述"""
    for key, desc in _INDUSTRY_BUYING_CYCLE.items():
        if key in industry or industry in key:
            return desc
    return "4-8 周，标准企业采购周期"


# ═══════════════════════════════════════════════════════
# 核心生成函数
# ═══════════════════════════════════════════════════════

def generate_nurture_plan(
    customer: dict,
    contacts_df,
    deals_df,
    activities_df,
    meeting_history: list = None,
) -> dict:
    """
    调用 DeepSeek API 生成分阶段培育计划。

    Args:
        customer: 客户信息 dict（来自 customers_df 的一行）
        contacts_df: 联系人 DataFrame
        deals_df: 商机 DataFrame
        activities_df: 活动 DataFrame
        meeting_history: 会议记录列表（可选）

    Returns:
        {
            "当前阶段评估": str,
            "阶段判断依据": str,
            "培育总时长": str,
            "培育步骤": [{周次, 目标, 内容主题, 触达渠道, 具体建议}, ...],
            "转销售信号": [str, ...],
            "预期转化率提升": str,
            "风险提示": str,
            "注意事项": str,
        }
    """
    customer_id = customer.get("客户ID", "")

    # ── 1. 构建上下文 ──────────────────────────────────

    industry = customer.get("行业", "未知")
    buying_cycle = _get_industry_cycle(industry)

    context_parts = [
        f"【客户信息】",
        f"公司名称：{customer.get('公司名称', '未知')}",
        f"行业：{industry}",
        f"行业采购周期参考：{buying_cycle}",
        f"员工规模：{customer.get('员工规模', '未知')}",
        f"区域：{customer.get('区域', '未知')}",
        f"客户状态：{customer.get('状态', '未知')}",
        f"创建日期：{customer.get('创建日期', '未知')}",
        f"最后跟进：{customer.get('最后跟进', '未知')}",
    ]

    # 计算客户已存在天数
    created_str = customer.get("创建日期", "")
    try:
        created_date = datetime.strptime(created_str, "%Y-%m-%d")
        days_exist = (datetime.now() - created_date).days
        context_parts.append(f"已建档天数：{days_exist} 天")
    except Exception:
        pass

    # 联系人信息
    if contacts_df is not None:
        customer_contacts = contacts_df[contacts_df["所属客户ID"] == customer_id]
        decision_makers = customer_contacts[customer_contacts["是否决策人"] == True]
        context_parts.append(f"\n【联系人概况】共 {len(customer_contacts)} 人，其中决策人 {len(decision_makers)} 人")
        if len(decision_makers) > 0:
            dm_info = "、".join(
                f"{row['姓名']}({row['职位']})"
                for _, row in decision_makers.iterrows()
            )
            context_parts.append(f"决策人：{dm_info}")

    # 关联商机
    if deals_df is not None:
        customer_deals = deals_df[deals_df["关联客户ID"] == customer_id]
        active_deals = customer_deals[~customer_deals["阶段"].isin(["已成交", "已关闭"])]
        if len(customer_deals) > 0:
            context_parts.append(f"\n【商机概况】共 {len(customer_deals)} 条，"
                               f"活跃 {len(active_deals)} 条，"
                               f"总金额 ¥{customer_deals['金额'].sum():,.0f}")

    # 活动统计
    if activities_df is not None:
        customer_acts = activities_df[activities_df["关联客户ID"] == customer_id]
        if len(customer_acts) > 0:
            # 按类型统计
            type_counts = customer_acts["类型"].value_counts().to_dict()
            type_summary = "、".join(f"{t}{c}次" for t, c in type_counts.items())
            context_parts.append(f"\n【活动统计】共 {len(customer_acts)} 次（{type_summary}）")

            # 最近活动日期
            try:
                last_date = customer_acts["日期"].max()
                days_since = (datetime.now() - datetime.strptime(last_date, "%Y-%m-%d")).days
                context_parts.append(f"最近活动：{last_date}（{days_since} 天前）")
            except Exception:
                pass
        else:
            context_parts.append(f"\n【活动统计】暂无活动记录")

    # 会议记录
    if meeting_history:
        customer_meetings = [
            m for m in meeting_history
            if m.get("客户ID") == customer_id
        ]
        if customer_meetings:
            context_parts.append(f"\n【历史会议】共 {len(customer_meetings)} 次")
            context_parts.append(f"最近会议日期：{customer_meetings[-1].get('日期', '未知')}")
            # 提取情绪趋势
            emotions = [
                m.get("分析结果", {}).get("整体情绪", "")
                for m in customer_meetings
            ]
            context_parts.append(f"情绪变化：{' → '.join(emotions)}")

    context = "\n".join(context_parts)

    # ── 2. 调用 API ────────────────────────────────────

    task_desc = f"""
【任务】为以上客户设计一套分阶段培育计划。

客户当前状态为「{customer.get('状态', '')}」，请根据客户画像和互动历史：
1. 判断客户当前所处的购买阶段
2. 设计 3-5 步培育动作
3. 明确转销售的信号

请输出 JSON 格式的培育计划。"""

    try:
        result = call_deepseek_json(
            prompt=f"{context}\n\n{task_desc}",
            system_prompt=NURTURE_SYSTEM_PROMPT,
            temperature=0.1,
            max_tokens=1536,
        )
        return _normalize_nurture(result, customer)
    except Exception:
        return _build_fallback_nurture(customer)


def _normalize_nurture(raw: dict, customer: dict) -> dict:
    """对 API 返回结果做兜底规范化"""
    defaults = {
        "当前阶段评估": "认知阶段",
        "阶段判断依据": "基于客户画像和历史互动数据的综合评估",
        "培育总时长": "4-6 周",
        "培育步骤": [
            {
                "周次": 1,
                "目标": "建立认知",
                "内容主题": "行业洞察与方案介绍",
                "触达渠道": "邮件",
                "具体建议": "发送行业报告和公司介绍，建立专业形象",
            },
            {
                "周次": 2,
                "目标": "激发兴趣",
                "内容主题": "客户案例与价值展示",
                "触达渠道": "微信",
                "具体建议": "分享同行业标杆案例，引发客户兴趣",
            },
            {
                "周次": 3,
                "目标": "推动评估",
                "内容主题": "定制化 Demo 或试用",
                "触达渠道": "会议",
                "具体建议": "安排产品演示或试用，让客户亲身体验价值",
            },
        ],
        "转销售信号": ["客户主动询价", "决策人参与沟通", "要求正式报价"],
        "预期转化率提升": "+15%",
        "风险提示": "注意竞品动态，保持培育节奏",
        "注意事项": "根据客户反馈灵活调整培育节奏和内容",
    }

    for k, v in defaults.items():
        if k not in raw or raw[k] is None:
            raw[k] = v

    # 确保培育步骤是列表且结构正确
    if not isinstance(raw.get("培育步骤"), list) or len(raw["培育步骤"]) == 0:
        raw["培育步骤"] = defaults["培育步骤"]
    else:
        step_defaults = {
            "周次": 1,
            "目标": "持续推进",
            "内容主题": "个性化触达",
            "触达渠道": "邮件",
            "具体建议": "根据客户画像执行触达动作",
        }
        for i, step in enumerate(raw["培育步骤"]):
            if not isinstance(step, dict):
                raw["培育步骤"][i] = dict(step_defaults, **{"周次": i + 1})
                continue
            for sk, sv in step_defaults.items():
                if sk not in step or step[sk] is None:
                    step[sk] = sv
            step["周次"] = step.get("周次", i + 1)

    # 确保转销售信号是列表
    if not isinstance(raw.get("转销售信号"), list):
        raw["转销售信号"] = defaults["转销售信号"]

    return raw


def _build_fallback_nurture(customer: dict) -> dict:
    """
    构建降级培育计划（API 不可用时使用）。
    根据客户状态匹配对应的预置模板，并用客户真实信息替换占位符。
    """
    status = customer.get("状态", "潜在客户")
    template = _FALLBACK_NURTURE_PLANS.get(status, _FALLBACK_NURTURE_PLANS["潜在客户"])

    company_name = customer.get("公司名称", "贵司")
    industry = customer.get("行业", "相关行业")

    def _replace_in_dict(obj, company, ind):
        """递归替换 dict/list/str 中的占位符"""
        if isinstance(obj, str):
            return obj.replace("{{公司名称}}", company).replace("{{行业}}", ind)
        elif isinstance(obj, dict):
            return {k: _replace_in_dict(v, company, ind) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [_replace_in_dict(item, company, ind) for item in obj]
        return obj

    result = _replace_in_dict(template, company_name, industry)

    # 添加降级标记
    if isinstance(result, dict):
        result["阶段判断依据"] = result.get("阶段判断依据", "") + " (⚠️ 离线模式 · 使用预置模板)"
        result["_fallback"] = True

    return result


# ═══════════════════════════════════════════════════════
# 便捷函数
# ═══════════════════════════════════════════════════════

def get_nurture_stage_badge(stage: str) -> tuple[str, str]:
    """
    根据培育阶段返回 (颜色, 图标)。

    Returns:
        (hex_color, icon_emoji)
    """
    stage_map = {
        "认知阶段": ("#4285f4", "🔵"),
        "兴趣阶段": ("#34a853", "🟢"),
        "评估阶段": ("#f9ab00", "🟡"),
        "决策阶段": ("#ea4335", "🔴"),
    }
    for key, (color, icon) in stage_map.items():
        if key in stage:
            return color, icon
    return ("#9aa0a6", "⚪")


def get_channel_icon(channel: str) -> str:
    """根据触达渠道返回图标"""
    icons = {
        "邮件": "📧",
        "微信": "💬",
        "电话": "📞",
        "会议": "📅",
        "混合": "🔀",
    }
    for key, icon in icons.items():
        if key in channel:
            return icon
    return "📌"
