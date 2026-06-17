"""
下一步最佳行动推荐 — Next Best Action 🤖
根据客户生命周期阶段 + DeepSeek API 生成个性化行动建议
"""

from datetime import datetime, timedelta
from src.ai.deepseek_client import call_deepseek_json

# ── 生命周期判定 ──────────────────────────────────────

def determine_lifecycle_stage(customer: dict, activities_df, deals_df) -> str:
    """
    根据客户数据判定生命周期阶段。

    Returns:
        "new" / "active" / "high_value" / "at_risk" / "dormant"
    """
    customer_id = customer["客户ID"]

    # 创建日期
    created_str = customer.get("创建日期", "")
    try:
        created_date = datetime.strptime(created_str, "%Y-%m-%d")
        days_since_created = (datetime.now() - created_date).days
    except Exception:
        days_since_created = 100

    # 最后跟进
    last_followup_str = customer.get("最后跟进", "")
    try:
        last_date = datetime.strptime(last_followup_str, "%Y-%m-%d")
        days_since_last = (datetime.now() - last_date).days
    except Exception:
        days_since_last = 30

    # 关联商机成交情况
    customer_deals = deals_df[deals_df["关联客户ID"] == customer_id]
    has_closed = any(d == "已成交" for d in customer_deals["阶段"])
    has_active_deal = any(d not in ["已成交", "已关闭"] for d in customer_deals["阶段"])
    total_value = customer_deals["金额"].sum()

    # 判定逻辑
    if days_since_created < 30:
        return "new"
    if has_closed and total_value > 500000:
        return "high_value"
    if days_since_last > 60:
        return "dormant"
    if days_since_last > 30 and not has_active_deal:
        return "at_risk"

    return "active"


STAGE_LABELS = {
    "new": "🌱 新客",
    "active": "🔄 活跃",
    "high_value": "💎 高价值",
    "at_risk": "⚠️ 流失风险",
    "dormant": "😴 沉默",
}


# ── NBA 推荐生成 ──────────────────────────────────────

NBA_SYSTEM_PROMPT = """你是一个 CRM 销售智能助手。根据客户档案，生成下一步最佳行动（Next Best Action）建议。

请以 JSON 格式输出：
{
  "推荐行动": "具体可执行的动作描述（20字以内）",
  "推荐理由": "基于数据分析的推荐原因（30字以内）",
  "预计转化率": "百分比数字（如 65%）",
  "优先级": "高/中/低",
  "建议时间窗口": "如：本周内 / 未来3天 / 本月",
  "话术建议": "推荐的沟通切入话术（30字以内）"
}

确保 JSON 合法有效。"""


def generate_nba(customer: dict, stage: str, activities_df, deals_df) -> dict:
    """
    调用 DeepSeek API 生成 NBA 推荐。

    Args:
        customer: 客户信息 dict
        stage: 生命周期阶段
        activities_df: 活动 DataFrame
        deals_df: 商机 DataFrame

    Returns:
        NBA 推荐 dict
    """
    customer_id = customer["客户ID"]
    recent_activities = activities_df[activities_df["关联客户ID"] == customer_id].head(3)
    customer_deals = deals_df[deals_df["关联客户ID"] == customer_id]

    context = f"""客户信息：
- 公司名称：{customer.get('公司名称', '')}
- 行业：{customer.get('行业', '')}
- 员工规模：{customer.get('员工规模', '')}
- 当前状态：{customer.get('状态', '')}
- 生命周期阶段：{STAGE_LABELS.get(stage, stage)}

商机情况：{len(customer_deals)} 条商机，总金额 {customer_deals['金额'].sum():,} 元
最近活动：{'；'.join(recent_activities['摘要'].tolist()[:3]) if len(recent_activities) > 0 else '无'}"""

    result = call_deepseek_json(
        prompt=f"请为以下客户推荐下一步最佳行动：\n\n{context}",
        system_prompt=NBA_SYSTEM_PROMPT,
        temperature=0.5,
        max_tokens=512,
    )

    return _normalize_nba(result)


def _normalize_nba(raw: dict) -> dict:
    defaults = {
        "推荐行动": "安排一次客户回访",
        "推荐理由": "保持客户关系维护",
        "预计转化率": "50%",
        "优先级": "中",
        "建议时间窗口": "本周内",
        "话术建议": "关注客户需求变化",
    }
    for k, v in defaults.items():
        if k not in raw or raw[k] is None:
            raw[k] = v
    return raw
