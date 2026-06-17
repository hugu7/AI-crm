"""
客户关系健康度分析 — Relationship Health 🤖
跨会议聚合分析 + 多维评分 + 趋势追踪 + AI 综合评语
"""

from datetime import datetime, timedelta
from collections import Counter, defaultdict

# ── 健康度等级定义 ────────────────────────────────────

HEALTH_LEVELS = {
    (85, 101): ("优秀", "#34a853", "🟢"),
    (70, 85):  ("良好", "#4285f4", "🔵"),
    (50, 70):  ("一般", "#f9ab00", "🟡"),
    (30, 50):  ("风险", "#ea4335", "🟠"),
    (0, 30):   ("危险", "#c5221f", "🔴"),
}


def _get_health_level(score: int) -> tuple:
    """根据分数返回 (等级名称, 颜色, 图标)"""
    for (lo, hi), level in HEALTH_LEVELS.items():
        if lo <= score < hi:
            return level
    return ("未知", "#9aa0a6", "⚪")


# ═══════════════════════════════════════════════════════
# 核心分析函数
# ═══════════════════════════════════════════════════════

def analyze_customer_relationship(
    customer_id: str,
    meeting_history: list[dict],
    activities_df,
    deals_df,
    tickets_df,
) -> dict:
    """
    综合多维度数据分析客户关系健康度。

    Args:
        customer_id: 客户ID
        meeting_history: 全部会议记录列表
        activities_df: 活动 DataFrame
        deals_df: 商机 DataFrame
        tickets_df: 工单 DataFrame

    Returns:
        完整的健康度分析报告 dict
    """
    # 1. 筛选该客户的会议
    customer_meetings = [
        m for m in meeting_history
        if m.get("客户ID") == customer_id
    ]
    customer_meetings.sort(key=lambda x: x.get("日期", ""))

    # 2. 收集关联数据
    customer_activities = (
        activities_df[activities_df["关联客户ID"] == customer_id]
        if activities_df is not None and not activities_df.empty else None
    )
    customer_deals = (
        deals_df[deals_df["关联客户ID"] == customer_id]
        if deals_df is not None and not deals_df.empty else None
    )
    customer_tickets = (
        tickets_df[tickets_df["关联客户ID"] == customer_id]
        if tickets_df is not None and not tickets_df.empty else None
    )

    # 3. 各维度评分
    freq_detail = _score_communication_frequency(customer_meetings)
    sentiment_detail = _score_sentiment_trend(customer_meetings)
    deal_detail = _score_deal_progress(customer_deals)
    ticket_detail = _score_ticket_status(customer_tickets)
    activity_detail = _score_recent_activity(customer_activities)

    total_score = sum([
        freq_detail["得分"],
        sentiment_detail["得分"],
        deal_detail["得分"],
        ticket_detail["得分"],
        activity_detail["得分"],
    ])

    health_level, health_color, health_icon = _get_health_level(total_score)

    # 4. 趋势箭头
    trend_arrow = _compute_trend_arrow(customer_meetings)

    # 5. 沟通频次时间序列
    freq_timeline = _build_frequency_timeline(customer_meetings)

    # 6. 情绪走势
    sentiment_trajectory = _build_sentiment_trajectory(customer_meetings)

    # 7. 痛点演变
    pain_evolution = _build_pain_evolution(customer_meetings)

    # 8. 竞品追踪
    competitor_tracking = _build_competitor_tracking(customer_meetings)

    # 9. 待办完成率
    todo_completion = _calculate_todo_completion(customer_meetings)

    # 10. 风险信号
    risk_signals = _detect_risk_signals(
        customer_meetings, customer_activities,
        customer_deals, customer_tickets,
    )

    # 11. 组装报告
    report = {
        "客户ID": customer_id,
        "健康度评分": total_score,
        "健康度等级": health_level,
        "健康度颜色": health_color,
        "健康度图标": health_icon,
        "趋势箭头": trend_arrow,
        "评分明细": {
            "沟通频次": freq_detail,
            "情绪趋势": sentiment_detail,
            "商机进展": deal_detail,
            "工单状态": ticket_detail,
            "最近活动": activity_detail,
        },
        "沟通频次": freq_timeline,
        "情绪走势": sentiment_trajectory,
        "痛点演变": pain_evolution,
        "竞品追踪": competitor_tracking,
        "待办完成率": todo_completion,
        "AI综合评语": "",  # 由 UI 触发 AI 生成后填充
        "风险信号": risk_signals,
        "会议总数": len(customer_meetings),
        "首次会议日期": customer_meetings[0]["日期"] if customer_meetings else "",
        "最近会议日期": customer_meetings[-1]["日期"] if customer_meetings else "",
    }

    return report


# ═══════════════════════════════════════════════════════
# 评分子函数
# ═══════════════════════════════════════════════════════

def _score_communication_frequency(meetings: list[dict]) -> dict:
    """沟通频次评分（满分25）"""
    if not meetings:
        return {"得分": 0, "满分": 25, "说明": "无会议记录", "百分比": 0}

    # 计算覆盖的月份数
    dates = []
    for m in meetings:
        try:
            dates.append(datetime.strptime(m["日期"], "%Y-%m-%d"))
        except (ValueError, KeyError):
            pass

    if not dates:
        return {"得分": 0, "满分": 25, "说明": "日期解析失败", "百分比": 0}

    min_date = min(dates)
    max_date = max(dates)
    months_span = max(1, (max_date.year - min_date.year) * 12 + (max_date.month - min_date.month) + 1)

    avg_per_month = len(dates) / months_span

    if avg_per_month >= 2:
        score = 25
        desc = f"近{months_span}月月均{avg_per_month:.1f}次，沟通密集"
    elif avg_per_month >= 1:
        score = 20
        desc = f"近{months_span}月月均{avg_per_month:.1f}次，保持联系"
    elif avg_per_month >= 0.5:
        score = 12
        desc = f"近{months_span}月月均{avg_per_month:.1f}次，频次偏低"
    else:
        score = 5
        desc = f"近{months_span}月月均{avg_per_month:.1f}次，沟通稀疏"

    return {"得分": score, "满分": 25, "说明": desc, "百分比": int(score / 25 * 100)}


def _score_sentiment_trend(meetings: list[dict]) -> dict:
    """情绪趋势评分（满分25）—— 基于已分析的会议记录"""
    analyzed = [
        m for m in meetings
        if m.get("分析结果") and m["分析结果"].get("整体情绪")
    ]

    if not analyzed:
        return {"得分": 13, "满分": 25, "说明": "会议尚未AI分析，无法评估情绪趋势", "百分比": 50}

    sentiment_score_map = {"积极": 3, "中性": 2, "消极": 1}
    scores = [sentiment_score_map.get(m["分析结果"]["整体情绪"], 2) for m in analyzed]

    if len(analyzed) == 1:
        s = scores[0]
        if s == 3:
            score, desc = 20, "最近会议情绪积极"
        elif s == 1:
            score, desc = 8, "最近会议情绪消极"
        else:
            score, desc = 15, "最近会议情绪中性"
        return {"得分": score, "满分": 25, "说明": desc, "百分比": int(score / 25 * 100)}

    # 多轮会议：综合首尾趋势 + 整体斜率 + 最近情绪
    first_s = scores[0]
    last_s = scores[-1]
    avg_all = sum(scores) / len(scores)

    # 首尾对比：末次 vs 首次
    if last_s > first_s:
        trend_score = 10  # 上升趋势
    elif last_s == first_s:
        trend_score = 6   # 持平
    else:
        trend_score = 2   # 下降

    # 整体平均：积极=10分，中性=6分，消极=2分
    if avg_all >= 2.8:
        avg_score = 10
    elif avg_all >= 2.2:
        avg_score = 6
    else:
        avg_score = 2

    # 最近一次情绪加分
    if last_s == 3:
        recent_bonus = 5
    elif last_s == 2:
        recent_bonus = 3
    else:
        recent_bonus = 0

    total = trend_score + avg_score + recent_bonus

    # 生成说明
    parts = []
    if last_s > first_s:
        parts.append("情绪整体改善")
    elif last_s < first_s:
        parts.append("情绪下滑需关注")
    else:
        parts.append("情绪保持稳定")

    if avg_all >= 2.8:
        parts.append("整体氛围积极")
    elif avg_all >= 2.2:
        parts.append("整体氛围中性")
    else:
        parts.append("整体氛围消极")

    desc = "，".join(parts)

    return {"得分": total, "满分": 25, "说明": desc, "百分比": int(total / 25 * 100)}


def _score_deal_progress(deals_df) -> dict:
    """商机进展评分（满分20）"""
    if deals_df is None or deals_df.empty:
        return {"得分": 0, "满分": 20, "说明": "无关联商机", "百分比": 0}

    active_deals = deals_df[~deals_df["阶段"].isin(["已成交", "已关闭"])]
    won_deals = deals_df[deals_df["阶段"] == "已成交"]

    active_count = len(active_deals)
    won_count = len(won_deals)

    if won_count > 0:
        score = 20
        desc = f"已成交{won_count}个商机"
    elif active_count >= 2:
        score = 18
        desc = f"{active_count}个商机推进中"
    elif active_count == 1:
        score = 13
        desc = "1个商机推进中"
    else:
        # 有商机但都已关闭
        score = 5
        desc = "商机均已关闭，无活跃商机"

    return {"得分": score, "满分": 20, "说明": desc, "百分比": int(score / 20 * 100)}


def _score_ticket_status(tickets_df) -> dict:
    """工单状态评分（满分15）"""
    if tickets_df is None or tickets_df.empty:
        return {"得分": 15, "满分": 15, "说明": "无工单记录", "百分比": 100}

    unresolved = tickets_df[~tickets_df["状态"].isin(["已解决", "已关闭"])]
    high_priority = unresolved[unresolved["优先级"].isin(["紧急", "高"])]

    unresolved_count = len(unresolved)
    high_count = len(high_priority)

    if unresolved_count == 0:
        score = 15
        desc = "所有工单已解决"
    elif high_count > 0:
        score = 4
        desc = f"{high_count}个高优先级工单待处理"
    elif unresolved_count <= 2:
        score = 10
        desc = f"{unresolved_count}个普通工单处理中"
    else:
        score = 6
        desc = f"{unresolved_count}个工单未解决"

    return {"得分": score, "满分": 15, "说明": desc, "百分比": int(score / 15 * 100)}


def _score_recent_activity(activities_df) -> dict:
    """最近活动评分（满分15）"""
    if activities_df is None or activities_df.empty:
        return {"得分": 0, "满分": 15, "说明": "无活动记录", "百分比": 0}

    # 找到最近一次活动日期
    latest_str = None
    try:
        dates_series = activities_df["日期"].dropna()
        if not dates_series.empty:
            latest_str = sorted(dates_series, reverse=True)[0]
    except (KeyError, TypeError):
        pass

    if not latest_str:
        return {"得分": 0, "满分": 15, "说明": "无法解析活动日期", "百分比": 0}

    try:
        latest_date = datetime.strptime(latest_str[:10], "%Y-%m-%d")
        days_ago = (datetime.now() - latest_date).days
    except ValueError:
        return {"得分": 0, "满分": 15, "说明": "日期解析失败", "百分比": 0}

    if days_ago <= 7:
        score = 15
        desc = f"最近活动{days_ago}天前，非常活跃"
    elif days_ago <= 30:
        score = 10
        desc = f"最近活动{days_ago}天前，较为活跃"
    elif days_ago <= 90:
        score = 5
        desc = f"最近活动{days_ago}天前，活跃度偏低"
    else:
        score = 0
        desc = f"最近活动{days_ago}天前，长期未联系"

    return {"得分": score, "满分": 15, "说明": desc, "百分比": int(score / 15 * 100)}


# ═══════════════════════════════════════════════════════
# 趋势与聚合分析
# ═══════════════════════════════════════════════════════

def _compute_trend_arrow(meetings: list[dict]) -> str:
    """基于情绪趋势计算箭头（与 _score_sentiment_trend 逻辑一致）"""
    analyzed = [
        m for m in meetings
        if m.get("分析结果") and m["分析结果"].get("整体情绪")
    ]
    if len(analyzed) < 2:
        return "→"

    sentiment_map = {"积极": 3, "中性": 2, "消极": 1}
    scores = [sentiment_map.get(m["分析结果"]["整体情绪"], 2) for m in analyzed]

    first_s = scores[0]
    last_s = scores[-1]

    if last_s > first_s:
        return "↑"
    elif last_s < first_s:
        return "↓"
    return "→"


def _build_frequency_timeline(meetings: list[dict]) -> list[dict]:
    """构建月度沟通频次时间序列"""
    monthly = defaultdict(int)
    for m in meetings:
        try:
            dt = datetime.strptime(m["日期"], "%Y-%m-%d")
            month_key = dt.strftime("%Y-%m")
            monthly[month_key] += 1
        except (ValueError, KeyError):
            pass

    result = [{"月份": k, "会议次数": v} for k, v in sorted(monthly.items())]
    return result


def _build_sentiment_trajectory(meetings: list[dict]) -> list[dict]:
    """构建情绪走势数据"""
    trajectory = []
    for m in meetings:
        analysis = m.get("分析结果")
        sentiment = "未知"
        if analysis and analysis.get("整体情绪"):
            sentiment = analysis["整体情绪"]

        trajectory.append({
            "日期": m.get("日期", ""),
            "标题": m.get("标题", m.get("会议ID", "")),
            "情绪": sentiment,
        })
    return trajectory


def _build_pain_evolution(meetings: list[dict]) -> dict:
    """构建痛点演变分析"""
    analyzed = [
        m for m in meetings
        if m.get("分析结果") and m["分析结果"].get("客户核心痛点")
    ]

    if not analyzed:
        return {
            "首次痛点": [],
            "最近痛点": [],
            "已解决": [],
            "新增": [],
            "持续": [],
        }

    first_pains = set(analyzed[0]["分析结果"].get("客户核心痛点", []))
    last_pains = set(analyzed[-1]["分析结果"].get("客户核心痛点", []))

    resolved = first_pains - last_pains
    new_pains = last_pains - first_pains
    persistent = first_pains & last_pains

    return {
        "首次痛点": list(first_pains),
        "最近痛点": list(last_pains),
        "已解决": list(resolved),
        "新增": list(new_pains),
        "持续": list(persistent),
    }


def _build_competitor_tracking(meetings: list[dict]) -> list[dict]:
    """构建竞品追踪列表"""
    competitor_map = defaultdict(lambda: {"提及次数": 0, "首次提及": "", "最近提及": "", "提及内容": []})

    for m in meetings:
        analysis = m.get("分析结果")
        if not analysis:
            continue
        competitors = analysis.get("竞品提及", [])
        if not competitors:
            continue

        date = m.get("日期", "")
        for comp in competitors:
            # 兼容两种格式：dict 和 string
            if isinstance(comp, dict):
                name = comp.get("竞品名称", comp.get("name", "未知竞品"))
                content = comp.get("提及内容", comp.get("content", ""))
            else:
                name = str(comp)
                content = ""

            entry = competitor_map[name]
            entry["提及次数"] += 1
            if not entry["首次提及"] or date < entry["首次提及"]:
                entry["首次提及"] = date
            if not entry["最近提及"] or date > entry["最近提及"]:
                entry["最近提及"] = date
            if content:
                entry["提及内容"].append(content)

    result = []
    for name, data in competitor_map.items():
        result.append({
            "竞品名称": name,
            "提及次数": data["提及次数"],
            "首次提及": data["首次提及"],
            "最近提及": data["最近提及"],
            "提及内容": data["提及内容"],
        })

    result.sort(key=lambda x: x["提及次数"], reverse=True)
    return result


def _calculate_todo_completion(meetings: list[dict]) -> str:
    """计算待办完成率"""
    total = 0
    completed = 0

    for m in meetings:
        analysis = m.get("分析结果")
        if not analysis:
            continue
        todos = analysis.get("待办事项", [])
        for t in todos:
            total += 1
            if t.get("已完成", False):
                completed += 1

    if total == 0:
        return "暂无待办"

    pct = int(completed / total * 100)
    return f"{pct}% ({completed}/{total})"


def _detect_risk_signals(
    meetings: list[dict],
    activities_df,
    deals_df,
    tickets_df,
) -> list[str]:
    """检测风险信号"""
    signals = []

    # 30天无会议
    if meetings:
        last_date_str = meetings[-1].get("日期", "")
        try:
            last_date = datetime.strptime(last_date_str, "%Y-%m-%d")
            if (datetime.now() - last_date).days > 30:
                signals.append("30天无会议")
        except ValueError:
            pass
    else:
        signals.append("无会议记录")

    # 竞品提及增多
    competitor_count = 0
    for m in meetings:
        analysis = m.get("分析结果")
        if analysis:
            competitor_count += len(analysis.get("竞品提及", []))

    if competitor_count >= 3:
        signals.append("竞品频繁提及")

    # 高优工单未解决
    if tickets_df is not None and not tickets_df.empty:
        high_unresolved = len(
            tickets_df[(~tickets_df["状态"].isin(["已解决", "已关闭"])) &
                        (tickets_df["优先级"].isin(["紧急", "高"]))]
        )
        if high_unresolved > 0:
            signals.append(f"{high_unresolved}个高优工单待处理")

    # 无活跃商机
    if deals_df is not None and not deals_df.empty:
        active = deals_df[~deals_df["阶段"].isin(["已成交", "已关闭"])]
        if len(deals_df) > 0 and len(active) == 0:
            signals.append("无活跃商机")

    return signals


# ═══════════════════════════════════════════════════════
# AI 综合评语（可选，由 UI 触发）
# ═══════════════════════════════════════════════════════

RELATIONSHIP_HEALTH_PROMPT = """你是一位资深的客户关系管理顾问。根据以下客户的多维度健康度分析数据，生成一段简短、有洞察的综合评语。

要求：
1. 评语控制在 100 字以内
2. 点出最关键的 1-2 个发现
3. 给出可操作的建议
4. 语气专业但友好

请返回 JSON：
{
  "综合评语": "一段话",
  "关键发现": ["发现1", "发现2"],
  "建议行动": "一句话行动建议"
}"""


def generate_ai_assessment(report: dict) -> dict:
    """
    调用 DeepSeek 为健康度报告生成 AI 综合评语。

    Args:
        report: analyze_customer_relationship 返回的报告 dict

    Returns:
        {"综合评语": str, "关键发现": list, "建议行动": str}
    """
    # 构建评分摘要
    score_details = report.get("评分明细", {})
    score_lines = []
    for dim, detail in score_details.items():
        score_lines.append(f"- {dim}：{detail.get('得分',0)}/{detail.get('满分',0)} — {detail.get('说明','')}")

    risk_signals = report.get("风险信号", [])
    risk_text = "、".join(risk_signals) if risk_signals else "无"

    prompt = f"""请分析以下客户关系健康度数据：

客户ID：{report.get('客户ID', '未知')}
健康度评分：{report['健康度评分']}/100（{report['健康度等级']}）
趋势：{report['趋势箭头']}
会议总数：{report['会议总数']}次
首次会议：{report.get('首次会议日期', '无')}
最近会议：{report.get('最近会议日期', '无')}

评分明细：
{chr(10).join(score_lines)}

风险信号：{risk_text}

请生成综合评语。"""

    try:
        from src.ai.deepseek_client import call_deepseek_json
        result = call_deepseek_json(
            prompt=prompt,
            system_prompt=RELATIONSHIP_HEALTH_PROMPT,
            temperature=0.5,
            max_tokens=512,
        )
        return {
            "综合评语": result.get("综合评语", "数据不足，无法生成评语"),
            "关键发现": result.get("关键发现", []),
            "建议行动": result.get("建议行动", ""),
        }
    except Exception:
        return {
            "综合评语": "",
            "关键发现": [],
            "建议行动": "",
        }


# ═══════════════════════════════════════════════════════
# 批量分析（用于健康度排行榜）
# ═══════════════════════════════════════════════════════

def analyze_all_customers(
    meeting_history: list[dict],
    activities_df,
    deals_df,
    tickets_df,
) -> list[dict]:
    """
    为所有有会议记录的客户生成健康度摘要。

    Returns:
        [{客户ID, 客户名称, 健康度评分, 健康度等级, 健康度颜色, 健康度图标,
          趋势箭头, 会议总数, 最近会议日期, 风险信号}, ...]
    """
    # 获取所有有关联会议的客户
    customer_ids = set()
    customer_names = {}
    for m in meeting_history:
        cid = m.get("客户ID", "")
        if cid:
            customer_ids.add(cid)
            customer_names[cid] = m.get("客户名称", "未知")

    summaries = []
    for cid in customer_ids:
        report = analyze_customer_relationship(
            cid, meeting_history, activities_df, deals_df, tickets_df
        )
        report["客户名称"] = customer_names.get(cid, "未知")
        summaries.append(report)

    # 按健康度评分降序
    summaries.sort(key=lambda x: x["健康度评分"], reverse=True)
    return summaries
