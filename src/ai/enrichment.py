"""
企业数据自动富化 — Data Enrichment 🤖
使用 DeepSeek API 根据公司名称补全企业档案信息
"""

from src.ai.deepseek_client import call_deepseek_json

# ── 系统提示词 ────────────────────────────────────────

ENRICH_SYSTEM_PROMPT = """你是一个企业信息数据库查询助手。用户提供公司名称，你需要返回该公司的详细工商信息和企业画像。

请始终以 JSON 格式输出，字段如下：
{
  "公司全称": "完整的工商注册名称",
  "成立日期": "YYYY-MM-DD 格式",
  "注册资本": "如：5000万元人民币",
  "员工规模": "如：500-1000人",
  "所属行业": "具体行业细分",
  "主营业务": "公司核心业务描述（50字以内）",
  "融资轮次": "如：B轮 / 未融资 / 已上市",
  "融资金额": "最近一轮融资金额，如：2亿元人民币",
  "投资方": "主要投资机构，逗号分隔",
  "高管团队": {"CEO": "姓名", "CTO": "姓名", "CFO": "姓名"},
  "近期动态": ["动态1（20字以内）", "动态2", "动态3"],
  "数据来源": "模拟企业数据库"
}

如果是知名公司，请使用真实信息；如果是虚构或不知名公司，请生成合理的模拟数据。
确保输出是合法的 JSON，不要包含 markdown 代码块标记。"""


# ── 富化函数 ──────────────────────────────────────────

def enrich_company(company_name: str) -> dict:
    """
    根据公司名称查询并补全企业档案信息。

    Args:
        company_name: 公司名称

    Returns:
        企业画像 dict
    """
    prompt = f"""请查询并返回以下公司的详细企业信息：

公司名称：{company_name}

请提供该公司的工商信息、融资情况、高管团队和近期动态。如果是知名企业请尽量使用真实信息，否则生成合理的商业数据。"""

    result = call_deepseek_json(
        prompt=prompt,
        system_prompt=ENRICH_SYSTEM_PROMPT,
        temperature=0.3,
        max_tokens=1024,
    )

    return _normalize_enrichment(result, company_name)


def _normalize_enrichment(raw: dict, company_name: str) -> dict:
    """规范化富化结果"""
    defaults = {
        "公司全称": company_name,
        "成立日期": "",
        "注册资本": "",
        "员工规模": "",
        "所属行业": "",
        "主营业务": "",
        "融资轮次": "",
        "融资金额": "",
        "投资方": "",
        "高管团队": {},
        "近期动态": [],
        "数据来源": "DeepSeek AI 生成",
    }

    for key, default in defaults.items():
        if key not in raw or raw[key] is None:
            raw[key] = default

    return raw
