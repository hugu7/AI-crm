"""
线索智能打分与排序 — Lead Scoring 🤖
规则引擎计算分数 + DeepSeek API 生成评分理由
"""

import random
from src.ai.deepseek_client import call_deepseek

# ── 评分权重 ──────────────────────────────────────────

WEIGHTS = {
    "职位级别": 30,
    "公司规模": 25,
    "行业匹配": 20,
    "行为信号": 25,
}

TARGET_INDUSTRIES = ["互联网/IT", "金融", "零售/电商", "医疗健康"]

# ── 评分函数 ──────────────────────────────────────────

def score_lead(deal: dict, contact: dict | None, customer: dict | None) -> dict:
    """
    对一条商机线索进行智能评分。

    Args:
        deal: 商机信息 dict
        contact: 关联联系人 dict（可选）
        customer: 关联客户 dict（可选）

    Returns:
        {
            "total_score": int (0-100),
            "level": "hot" / "warm" / "cold",
            "breakdown": {"维度": 得分, ...},
            "ai_reason": "AI 生成的评分理由"
        }
    """
    breakdown = {}

    # 1. 职位级别 (30分)
    if contact and contact.get("职位"):
        title = contact["职位"]
        if any(t in title for t in ["CEO", "CTO", "CFO", "VP", "总裁", "总经理", "总监"]):
            breakdown["职位级别"] = 30
        elif any(t in title for t in ["经理", "主管"]):
            breakdown["职位级别"] = 20
        else:
            breakdown["职位级别"] = 10
    else:
        breakdown["职位级别"] = 10

    # 2. 公司规模 (25分)
    if customer and customer.get("员工规模"):
        scale = customer["员工规模"]
        if "1000人以上" in scale:
            breakdown["公司规模"] = 25
        elif "501-1000" in scale:
            breakdown["公司规模"] = 20
        elif "201-500" in scale:
            breakdown["公司规模"] = 15
        elif "51-200" in scale:
            breakdown["公司规模"] = 10
        else:
            breakdown["公司规模"] = 5
    else:
        breakdown["公司规模"] = 5

    # 3. 行业匹配 (20分)
    if customer and customer.get("行业"):
        if customer["行业"] in TARGET_INDUSTRIES:
            breakdown["行业匹配"] = 20
        else:
            breakdown["行业匹配"] = 10
    else:
        breakdown["行业匹配"] = 10

    # 4. 行为信号 (25分) — 基于成交概率和阶段
    prob = deal.get("成交概率", 50)
    stage = deal.get("阶段", "线索")
    behavior_score = 0
    if prob >= 70:
        behavior_score += 15
    elif prob >= 40:
        behavior_score += 10
    else:
        behavior_score += 5

    # 阶段加分
    late_stages = ["商务谈判", "方案报价"]
    if stage in late_stages:
        behavior_score += 10
    elif stage in ["需求分析", "初步接触"]:
        behavior_score += 5

    breakdown["行为信号"] = min(behavior_score, 25)

    total = sum(breakdown.values())
    total = min(total, 100)

    # 分级
    if total >= 85:
        level = "hot"
        label = "🔥 优先跟进"
    elif total >= 40:
        level = "warm"
        label = "🔵 常规跟进"
    else:
        level = "cold"
        label = "⚪ 培育池"

    return {
        "total_score": total,
        "level": level,
        "label": label,
        "breakdown": breakdown,
    }


def generate_scoring_reason(deal: dict, score_result: dict, customer_name: str) -> str:
    """
    调用 DeepSeek API 生成评分理由说明。

    Args:
        deal: 商机信息
        score_result: score_lead 的返回结果
        customer_name: 客户名称

    Returns:
        AI 生成的评分理由文本
    """
    prompt = f"""请为以下 CRM 商机线索生成一段简短（2-3句话）的评分理由说明。

商机信息：
- 客户：{customer_name}
- 商机名称：{deal.get('商机名称', '')}
- 商机金额：{deal.get('金额', 0):,} 元
- 当前阶段：{deal.get('阶段', '')}
- 成交概率：{deal.get('成交概率', 0)}%

AI 评分结果：
- 总分：{score_result['total_score']}/100（{'热线索-优先跟进' if score_result['level']=='hot' else '温线索-常规跟进' if score_result['level']=='warm' else '冷线索-培育池'}）
- 职位级别：{score_result['breakdown'].get('职位级别', 0)}/30
- 公司规模：{score_result['breakdown'].get('公司规模', 0)}/25
- 行业匹配：{score_result['breakdown'].get('行业匹配', 0)}/20
- 行为信号：{score_result['breakdown'].get('行为信号', 0)}/25

请用中文生成，语气专业简洁。"""

    try:
        reason = call_deepseek(prompt, system_prompt="你是 CRM 系统的 AI 销售分析助手。", max_tokens=200)
        return reason.strip()
    except Exception:
        return f"该商机综合评分 {score_result['total_score']} 分，建议{'优先跟进' if score_result['level']=='hot' else '保持关注'}。"
