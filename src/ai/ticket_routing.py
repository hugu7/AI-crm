"""
智能工单路由与意图识别 — Ticket Routing 🤖
使用 DeepSeek API 进行意图分类、情绪分析和路由推荐
"""

from src.ai.deepseek_client import call_deepseek_json

# ── 系统提示词 ────────────────────────────────────────

ROUTING_SYSTEM_PROMPT = """你是一个智能工单路由系统。分析客户提交的工单内容，进行意图分类、情绪分析和路由推荐。

请以 JSON 格式输出：
{
  "意图分类": "产品故障 / 退款请求 / 功能咨询 / 投诉建议 / 账号问题 / 其他",
  "情绪判断": "愤怒 / 平静 / 满意",
  "紧急程度": "紧急 / 普通 / 低",
  "推荐处理组": "技术支持组 / 客服一组 / 客服二组 / VIP 客户组",
  "推荐处理人": "推荐的客服姓名",
  "路由理由": "为什么这样分配（30字以内）",
  "建议回复话术": "给客服的回复话术建议（50字以内）"
}

确保 JSON 合法有效。"""

# ── 客服资源池 ────────────────────────────────────────

SUPPORT_TEAM = [
    {"name": "林小红", "group": "VIP 客户组", "skills": ["投诉处理", "大客户关系"]},
    {"name": "黄大明", "group": "技术支持组", "skills": ["产品故障", "API", "技术问题"]},
    {"name": "吴晓燕", "group": "客服一组", "skills": ["功能咨询", "账号问题"]},
    {"name": "郑国栋", "group": "客服二组", "skills": ["退款处理", "投诉建议"]},
    {"name": "钱丽丽", "group": "技术支持组", "skills": ["产品故障", "系统报错"]},
]


# ── 分析函数 ──────────────────────────────────────────

def analyze_ticket(ticket_content: str) -> dict:
    """
    分析工单内容，返回意图分类、情绪判断和路由建议。

    Args:
        ticket_content: 工单内容文本

    Returns:
        分析结果 dict
    """
    prompt = f"""请分析以下客户工单内容：

{ticket_content}

可用客服资源：
{', '.join(f"{a['name']}({a['group']})" for a in SUPPORT_TEAM)}"""

    result = call_deepseek_json(
        prompt=prompt,
        system_prompt=ROUTING_SYSTEM_PROMPT,
        temperature=0.2,
        max_tokens=512,
    )

    return _normalize_routing_result(result)


def _normalize_routing_result(raw: dict) -> dict:
    defaults = {
        "意图分类": "功能咨询",
        "情绪判断": "平静",
        "紧急程度": "普通",
        "推荐处理组": "客服一组",
        "推荐处理人": "吴晓燕",
        "路由理由": "根据工单内容自动匹配",
        "建议回复话术": "",
    }
    for k, v in defaults.items():
        if k not in raw or raw[k] is None:
            raw[k] = v
    return raw


# ── 意图标签颜色映射 ──────────────────────────────────

INTENT_COLORS = {
    "产品故障": "#ea4335",
    "退款请求": "#f9ab00",
    "功能咨询": "#1a73e8",
    "投诉建议": "#9334e6",
    "账号问题": "#34a853",
    "其他": "#5f6368",
}

EMOTION_EMOJI = {
    "愤怒": "😡",
    "平静": "😐",
    "满意": "😊",
}
