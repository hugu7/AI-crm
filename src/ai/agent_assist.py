"""
客服知识库"智能外脑" — Agent Assist 🤖
本地 TF-IDF 匹配 + DeepSeek API 综合回答建议
"""

import re
from src.ai.deepseek_client import call_deepseek

# ── 知识库数据 ────────────────────────────────────────

KNOWLEDGE_BASE = [
    {"id": 1, "category": "产品使用", "question": "如何导入客户数据？",
     "answer": "在客户管理页面点击右上角「导入」按钮，支持 CSV 和 Excel 格式。上传后系统会自动匹配字段，您只需确认映射关系即可完成导入。"},
    {"id": 2, "category": "产品使用", "question": "数据看板的数据多久更新一次？",
     "answer": "标准版每 15 分钟自动刷新一次，专业版支持实时更新。您也可以点击看板右上角的刷新按钮手动更新。"},
    {"id": 3, "category": "产品使用", "question": "如何创建销售漏斗阶段？",
     "answer": "在设置 → 销售流程中可自定义漏斗阶段。系统默认包含：线索、初步接触、需求分析、方案报价、商务谈判、已成交、已关闭。"},
    {"id": 4, "category": "故障排除", "question": "系统登录失败怎么办？",
     "answer": "请先检查网络连接和账号密码是否正确。如仍无法登录，尝试清除浏览器缓存或使用无痕模式。若问题持续，联系技术支持重置密码。"},
    {"id": 5, "category": "故障排除", "question": "数据看板显示空白或报错？",
     "answer": "通常是浏览器缓存问题，请尝试 Ctrl+F5 强制刷新。如果问题仍存在，检查数据权限设置，确保当前账号有查看权限。"},
    {"id": 6, "category": "故障排除", "question": "API 接口调用超时怎么处理？",
     "answer": "请检查 API Key 是否有效，确认请求频率未超过限制（标准版 100次/分钟，专业版 500次/分钟）。如确认无误，联系技术支持排查。"},
    {"id": 7, "category": "退款政策", "question": "购买后可以退款吗？",
     "answer": "购买后 7 天内可申请全额退款。超过 7 天按实际使用天数折算退款，需联系客户经理提交退款申请，审批周期 3-5 个工作日。"},
    {"id": 8, "category": "退款政策", "question": "退款需要什么流程？",
     "answer": "提交退款申请 → 客户经理确认 → 财务审核（1-3天）→ 原路退款（3-5天）。需提供购买订单号和退款原因。"},
    {"id": 9, "category": "账号管理", "question": "如何添加新用户账号？",
     "answer": "管理员在设置 → 用户管理中点击「添加用户」，输入邮箱和角色即可。新用户会收到激活邮件，点击链接设置密码后即可使用。"},
    {"id": 10, "category": "账号管理", "question": "忘记密码怎么办？",
     "answer": "在登录页点击「忘记密码」，输入注册邮箱，系统会发送重置链接。如未收到邮件，请检查垃圾邮件箱或联系管理员手动重置。"},
    {"id": 11, "category": "账号管理", "question": "如何修改账号权限？",
     "answer": "管理员可在设置 → 用户管理中找到对应用户，点击「编辑权限」调整角色和数据访问范围。支持按模块和客户维度设置权限。"},
    {"id": 12, "category": "功能咨询", "question": "支持哪些第三方集成？",
     "answer": "支持企业微信、钉钉、飞书的消息推送，支持 Outlook/Gmail 邮件同步，支持金蝶/用友 ERP 对接，支持自定义 API 集成。"},
    {"id": 13, "category": "功能咨询", "question": "移动端可以使用吗？",
     "answer": "支持 iOS 和 Android 移动端，可在应用商店搜索下载。移动端支持查看客户、跟进记录、审批、数据看板等核心功能。"},
    {"id": 14, "category": "功能咨询", "question": "AI 功能需要额外付费吗？",
     "answer": "基础 AI 功能（线索评分、工单路由）包含在标准版中。高级 AI 功能（NLQ 查询、会议纪要）需要专业版或单独购买 AI 模块。"},
    {"id": 15, "category": "版本对比", "question": "标准版和专业版有什么区别？",
     "answer": "标准版：20账号、核心CRM、基础AI、15分钟刷新。专业版：50账号、全部AI功能、实时刷新、API对接、专属运维、定制报表。"},
]

# ── 简易关键词搜索 ────────────────────────────────────

def search_knowledge_base(query: str, top_k: int = 5) -> list[dict]:
    """
    基于关键词匹配搜索知识库。

    Args:
        query: 用户问题
        top_k: 返回结果数

    Returns:
        匹配的知识库条目列表（含 score）
    """
    query_lower = query.lower()
    results = []

    for item in KNOWLEDGE_BASE:
        score = 0
        # 关键词匹配
        text = f"{item['question']} {item['answer']} {item['category']}"

        # 简单分词匹配
        for word in re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', query_lower):
            if word in text.lower():
                score += 1

        if score > 0:
            results.append({"item": item, "score": score})

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]


# ── AI 综合回答 ──────────────────────────────────────

AGENT_ASSIST_PROMPT = """你是一个客服知识库助手。根据知识库中匹配到的 FAQ 条目，为客户问题生成综合回答建议。

请以简洁专业的中文回答，结构如下：
1. 直接回答客户问题
2. 补充相关操作建议（如有）
3. 推荐下一步操作

控制在 100 字以内。"""


def generate_answer_suggestion(query: str, matched_faqs: list[dict]) -> str:
    """
    调用 DeepSeek API，基于匹配的 FAQ 生成综合回答建议。

    Args:
        query: 客户问题
        matched_faqs: 匹配到的 FAQ 列表

    Returns:
        AI 综合回答建议
    """
    faq_text = "\n".join(
        f"- Q: {f['item']['question']}\n  A: {f['item']['answer']}"
        for f in matched_faqs[:3]
    )

    prompt = f"""客户问题：{query}

知识库匹配结果：
{faq_text}

请基于以上信息生成回答建议。"""

    try:
        return call_deepseek(prompt, system_prompt=AGENT_ASSIST_PROMPT, max_tokens=300)
    except Exception:
        # 降级：直接返回最佳匹配
        if matched_faqs:
            return f"建议回答：{matched_faqs[0]['item']['answer']}"
        return "未找到相关知识库条目，建议转接人工客服。"
