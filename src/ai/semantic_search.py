"""
AI 全域语义检索 — Semantic Search 🔍
混合搜索策略：DeepSeek 意图解析 + pandas 结构化筛选 + 关键词回退
"""

import re
import pandas as pd
from collections import defaultdict

# ── 搜索意图解析 System Prompt ───────────────────────

SEARCH_INTENT_PROMPT = """你是一个 CRM 数据搜索助手。用户用自然语言描述想找的内容，你需要将其转换为结构化的搜索条件。

系统中有以下数据表：
- customers: 客户表 (客户ID, 公司名称, 行业, 员工规模, 区域, 状态, 创建日期, 最后跟进, 联系电话, 官网)
  - 行业可选值：互联网/IT, 金融, 制造业, 零售/电商, 医疗健康, 教育, 房地产, 物流, 能源, 消费品
  - 状态可选值：潜在客户, 意向客户, 合作中, 已签约, 流失
  - 区域可选值：华东, 华南, 华北, 华中, 西南, 西北, 东北
- deals: 商机表 (商机ID, 商机名称, 关联客户ID, 金额, 阶段, 预计成交日, 负责人, 成交概率)
  - 阶段可选值：线索, 初步接触, 需求分析, 方案报价, 商务谈判, 已成交, 已关闭
  - 负责人可选值：张伟, 李娜, 王强, 赵敏, 陈磊, 刘芳, 孙涛, 周洋
- contacts: 联系人表 (联系人ID, 姓名, 职位, 所属客户ID, 电话, 邮箱, 是否决策人)
- tickets: 工单表 (工单ID, 标题, 内容, 关联客户ID, 状态, 优先级, 处理人, 处理组)
  - 状态可选值：待处理, 处理中, 已解决, 已关闭
  - 优先级可选值：紧急, 高, 普通, 低
- activities: 活动表 (活动ID, 类型, 摘要, 关联客户ID, 执行人, 日期)
  - 类型可选值：邮件, 电话, 会议, 微信, 备注

请分析用户的搜索意图，返回以下 JSON 格式（必须是合法 JSON）：
{
  "理解": "用一句话说明你如何理解这个搜索",
  "目标实体": ["customers", "deals", "contacts", "tickets", "activities"],
  "筛选条件": {
    "customers": {"行业": "指定值", "区域": "指定值", "状态": "指定值", "_name_keyword": "公司名关键词"},
    "deals": {"阶段": "指定值", "负责人": "指定值", "_min_amount": 最小金额数字},
    "contacts": {"_name_keyword": "姓名关键词", "是否决策人": true/false},
    "tickets": {"状态": "指定值", "优先级": "指定值", "_content_keyword": "内容关键词"},
    "activities": {"类型": "指定值", "_summary_keyword": "摘要关键词"}
  },
  "关键词": ["关键词1", "关键词2"],
  "排序": "relevance / date / amount"
}

注意：
- 只填写有明确意图的字段，不确定的字段不要填写
- "_name_keyword" 和 "_content_keyword" 用于模糊匹配
- "区域"请映射为：深圳/广州→华南, 上海/杭州/南京→华东, 北京→华北, 成都→西南, 武汉→华中, 西安→西北
- 如果没有明确指向，目标实体默认包含所有五张表"""


# ═══════════════════════════════════════════════════════
# 文本表示构建
# ═══════════════════════════════════════════════════════

def build_entity_texts(customers_df, contacts_df, deals_df, tickets_df, activities_df) -> dict:
    """
    为每张表的每一行生成可搜索的文本表示。

    Returns:
        {"customers": [{"id": str, "text": str, "row": dict}, ...], ...}
    """
    result = {}

    # 客户
    customer_texts = []
    for _, row in customers_df.iterrows():
        r = row.to_dict()
        text = (
            f"[客户] {r.get('客户ID','')} | {r.get('公司名称','')} | "
            f"行业:{r.get('行业','')} | 规模:{r.get('员工规模','')} | "
            f"区域:{r.get('区域','')} | 状态:{r.get('状态','')} | "
            f"最后跟进:{r.get('最后跟进','')}"
        )
        customer_texts.append({"id": r.get("客户ID", ""), "text": text, "row": r})
    result["customers"] = customer_texts

    # 商机
    deal_texts = []
    for _, row in deals_df.iterrows():
        r = row.to_dict()
        text = (
            f"[商机] {r.get('商机ID','')} | {r.get('商机名称','')} | "
            f"客户:{r.get('关联客户ID','')} | 金额:{r.get('金额','')} | "
            f"阶段:{r.get('阶段','')} | 负责人:{r.get('负责人','')} | "
            f"预计成交:{r.get('预计成交日','')} | 概率:{r.get('成交概率','')}%"
        )
        deal_texts.append({"id": r.get("商机ID", ""), "text": text, "row": r})
    result["deals"] = deal_texts

    # 联系人
    contact_texts = []
    for _, row in contacts_df.iterrows():
        r = row.to_dict()
        decision = "决策人" if r.get("是否决策人") else ""
        text = (
            f"[联系人] {r.get('联系人ID','')} | {r.get('姓名','')} | "
            f"职位:{r.get('职位','')} | 公司:{r.get('所属客户ID','')} | "
            f"电话:{r.get('电话','')} | 邮箱:{r.get('邮箱','')} {decision}"
        )
        contact_texts.append({"id": r.get("联系人ID", ""), "text": text, "row": r})
    result["contacts"] = contact_texts

    # 工单
    ticket_texts = []
    for _, row in tickets_df.iterrows():
        r = row.to_dict()
        text = (
            f"[工单] {r.get('工单ID','')} | {r.get('标题','')} | "
            f"内容:{r.get('内容','')} | 客户:{r.get('关联客户ID','')} | "
            f"状态:{r.get('状态','')} | 优先级:{r.get('优先级','')} | "
            f"处理人:{r.get('处理人','')} | 处理组:{r.get('处理组','')}"
        )
        ticket_texts.append({"id": r.get("工单ID", ""), "text": text, "row": r})
    result["tickets"] = ticket_texts

    # 活动
    activity_texts = []
    for _, row in activities_df.iterrows():
        r = row.to_dict()
        text = (
            f"[活动] {r.get('活动ID','')} | 类型:{r.get('类型','')} | "
            f"摘要:{r.get('摘要','')} | 客户:{r.get('关联客户ID','')} | "
            f"执行人:{r.get('执行人','')} | 日期:{r.get('日期','')}"
        )
        activity_texts.append({"id": r.get("活动ID", ""), "text": text, "row": r})
    result["activities"] = activity_texts

    return result


# ═══════════════════════════════════════════════════════
# 搜索执行
# ═══════════════════════════════════════════════════════

def execute_search(
    query: str,
    customers_df: pd.DataFrame,
    deals_df: pd.DataFrame,
    contacts_df: pd.DataFrame,
    tickets_df: pd.DataFrame,
    activities_df: pd.DataFrame,
    use_ai: bool = True,
) -> dict:
    """
    执行全域语义搜索。

    Args:
        query: 用户自然语言查询
        customers_df, deals_df, contacts_df, tickets_df, activities_df: 数据表
        use_ai: 是否使用 DeepSeek AI 意图解析（False 时回退到关键词匹配）

    Returns:
        {
            "query": str,
            "ai_understanding": str,
            "results": {"customers": [...], "deals": [...], ...},
            "total_count": int,
        }
    """
    # 尝试 AI 意图解析
    intent = None
    ai_understanding = ""
    if use_ai:
        try:
            intent = _parse_query_intent_with_ai(query, customers_df, deals_df, contacts_df)
            ai_understanding = intent.get("理解", "")
        except Exception:
            intent = None

    # 构建文本表示
    entity_texts = build_entity_texts(customers_df, contacts_df, deals_df, tickets_df, activities_df)

    if intent:
        results = _structured_search(intent, entity_texts, customers_df, deals_df, contacts_df, tickets_df, activities_df)
    else:
        # 降级：纯关键词匹配
        results = _keyword_fallback_search(query, entity_texts)
        if not ai_understanding:
            ai_understanding = f"关键词搜索：{query}"

    # 计算总数
    total_count = sum(len(v) for v in results.values())

    return {
        "query": query,
        "ai_understanding": ai_understanding,
        "results": results,
        "total_count": total_count,
    }


# ═══════════════════════════════════════════════════════
# Layer 1: DeepSeek 意图解析
# ═══════════════════════════════════════════════════════

def _parse_query_intent_with_ai(query: str, customers_df, deals_df, contacts_df) -> dict:
    """调用 DeepSeek 解析搜索意图"""
    from src.ai.deepseek_client import call_deepseek_json

    # 构建数据样本（帮助 AI 理解实际数据）
    sample_customers = customers_df[["公司名称", "行业", "区域", "状态"]].head(3).to_dict("records")
    sample_deals = deals_df[["商机名称", "金额", "阶段", "负责人"]].head(3).to_dict("records")

    prompt = f"""用户搜索："{query}"

数据样本（前3条）：
客户：{sample_customers}
商机：{sample_deals}

请分析搜索意图并返回结构化条件。"""

    result = call_deepseek_json(
        prompt=prompt,
        system_prompt=SEARCH_INTENT_PROMPT,
        temperature=0.1,
        max_tokens=1024,
    )
    return result


# ═══════════════════════════════════════════════════════
# Layer 2: 结构化搜索
# ═══════════════════════════════════════════════════════

def _structured_search(intent: dict, entity_texts: dict, customers_df, deals_df, contacts_df, tickets_df, activities_df) -> dict:
    """根据 AI 解析的结构化条件执行 pandas 筛选"""
    results = {"customers": [], "deals": [], "contacts": [], "tickets": [], "activities": []}
    filters = intent.get("筛选条件", {})
    target_entities = intent.get("目标实体", ["customers", "deals", "contacts", "tickets", "activities"])
    keywords = intent.get("关键词", [])

    # ── 客户筛选 ──
    if "customers" in target_entities:
        df = _apply_df_filters(customers_df, filters.get("customers", {}))
        # 模糊匹配
        name_kw = filters.get("customers", {}).get("_name_keyword", "")
        if name_kw:
            df = df[df["公司名称"].str.contains(name_kw, case=False, na=False)]

        matched = []
        for _, row in df.iterrows():
            r = row.to_dict()
            text = _find_entity_text(entity_texts["customers"], r["客户ID"])
            score = _calc_match_score(text, keywords + [name_kw])
            matched.append({
                "id": r["客户ID"], "type": "客户", "name": r["公司名称"],
                "subtitle": f"{r.get('行业','')} | {r.get('区域','')} | {r.get('状态','')}",
                "match_reason": _build_match_reason(r, filters.get("customers", {})),
                "score": score,
            })
        results["customers"] = sorted(matched, key=lambda x: x["score"], reverse=True)[:10]

    # ── 商机筛选 ──
    if "deals" in target_entities:
        df = _apply_df_filters(deals_df, filters.get("deals", {}))
        min_amount = filters.get("deals", {}).get("_min_amount", 0)
        if min_amount:
            df = df[df["金额"] >= min_amount]

        matched = []
        for _, row in df.iterrows():
            r = row.to_dict()
            text = _find_entity_text(entity_texts["deals"], r["商机ID"])
            score = _calc_match_score(text, keywords)
            matched.append({
                "id": r["商机ID"], "type": "商机", "name": r["商机名称"],
                "subtitle": f"¥{r.get('金额',''):,} | {r.get('阶段','')} | {r.get('负责人','')}",
                "match_reason": _build_match_reason(r, filters.get("deals", {})),
                "score": score,
                "customer_id": r.get("关联客户ID", ""),
            })
        results["deals"] = sorted(matched, key=lambda x: x["score"], reverse=True)[:10]

    # ── 联系人筛选 ──
    if "contacts" in target_entities:
        df = _apply_df_filters(contacts_df, filters.get("contacts", {}))
        name_kw = filters.get("contacts", {}).get("_name_keyword", "")
        if name_kw:
            df = df[df["姓名"].str.contains(name_kw, case=False, na=False)]
        is_decision = filters.get("contacts", {}).get("是否决策人")
        if is_decision is not None:
            df = df[df["是否决策人"] == is_decision]

        matched = []
        for _, row in df.iterrows():
            r = row.to_dict()
            text = _find_entity_text(entity_texts["contacts"], r["联系人ID"])
            score = _calc_match_score(text, keywords + [name_kw])
            matched.append({
                "id": r["联系人ID"], "type": "联系人", "name": r["姓名"],
                "subtitle": f"{r.get('职位','')} | {r.get('电话','')}",
                "match_reason": _build_match_reason(r, filters.get("contacts", {})),
                "score": score,
                "customer_id": r.get("所属客户ID", ""),
            })
        results["contacts"] = sorted(matched, key=lambda x: x["score"], reverse=True)[:10]

    # ── 工单筛选 ──
    if "tickets" in target_entities:
        df = _apply_df_filters(tickets_df, filters.get("tickets", {}))
        content_kw = filters.get("tickets", {}).get("_content_keyword", "")
        if content_kw:
            df = df[df["内容"].str.contains(content_kw, case=False, na=False) |
                    df["标题"].str.contains(content_kw, case=False, na=False)]

        matched = []
        for _, row in df.iterrows():
            r = row.to_dict()
            text = _find_entity_text(entity_texts["tickets"], r["工单ID"])
            score = _calc_match_score(text, keywords + [content_kw])
            matched.append({
                "id": r["工单ID"], "type": "工单", "name": r["标题"],
                "subtitle": f"{r.get('状态','')} | {r.get('优先级','')} | {r.get('处理人','')}",
                "match_reason": _build_match_reason(r, filters.get("tickets", {})),
                "score": score,
                "customer_id": r.get("关联客户ID", ""),
            })
        results["tickets"] = sorted(matched, key=lambda x: x["score"], reverse=True)[:10]

    # ── 活动筛选 ──
    if "activities" in target_entities:
        df = _apply_df_filters(activities_df, filters.get("activities", {}))
        summary_kw = filters.get("activities", {}).get("_summary_keyword", "")
        if summary_kw:
            df = df[df["摘要"].str.contains(summary_kw, case=False, na=False)]

        matched = []
        for _, row in df.iterrows():
            r = row.to_dict()
            text = _find_entity_text(entity_texts["activities"], r["活动ID"])
            score = _calc_match_score(text, keywords + [summary_kw])
            # 日期格式化
            date_str = str(r.get("日期", ""))[:10]
            matched.append({
                "id": r["活动ID"], "type": "活动", "name": r.get("摘要", r["活动ID"]),
                "subtitle": f"{r.get('类型','')} | {r.get('执行人','')} | {date_str}",
                "match_reason": _build_match_reason(r, filters.get("activities", {})),
                "score": score,
                "customer_id": r.get("关联客户ID", ""),
            })
        results["activities"] = sorted(matched, key=lambda x: x["score"], reverse=True)[:10]

    return results


# ═══════════════════════════════════════════════════════
# Layer 3: 关键词回退搜索
# ═══════════════════════════════════════════════════════

def _keyword_fallback_search(query: str, entity_texts: dict) -> dict:
    """纯关键词匹配回退方案（支持中文分词）"""
    results = {"customers": [], "deals": [], "contacts": [], "tickets": [], "activities": []}

    # 中文分词：空格分隔 + 2-gram 滑动窗口 + 完整字符串
    tokens = _tokenize_chinese_query(query)

    for entity_type, items in entity_texts.items():
        matched = []
        for item in items:
            text_lower = item["text"].lower()
            score = sum(1 for t in tokens if t and t.lower() in text_lower)
            if score > 0:
                r = item["row"]
                name_field = {
                    "customers": "公司名称",
                    "deals": "商机名称",
                    "contacts": "姓名",
                    "tickets": "标题",
                    "activities": "摘要",
                }.get(entity_type, "")

                name = str(r.get(name_field, item["id"])) if name_field else item["id"]
                subtitle = _build_fallback_subtitle(entity_type, r)

                matched.append({
                    "id": item["id"], "type": _type_label(entity_type),
                    "name": name, "subtitle": subtitle,
                    "match_reason": f"关键词匹配: {', '.join(tokens[:3])}",
                    "score": score,
                    "customer_id": r.get("关联客户ID") or r.get("所属客户ID", ""),
                })

        results[entity_type] = sorted(matched, key=lambda x: x["score"], reverse=True)[:10]

    return results


def _tokenize_chinese_query(query: str) -> list[str]:
    """
    中文查询分词：空格分隔 + 2-gram + 完整输入。
    例如 "深圳电商客户" → ["深圳电商客户", "深圳", "电商", "客户"]
    """
    tokens = []

    # 1. 完整字符串
    clean = query.strip()
    if clean:
        tokens.append(clean)

    # 2. 空格分隔
    parts = re.split(r'\s+', clean)
    for p in parts:
        if p and p != clean:
            tokens.append(p)

    # 3. 中文 2-gram 滑动窗口 (仅对纯中文部分)
    chinese_chars = re.findall(r'[\u4e00-\u9fff]', clean)
    if len(chinese_chars) >= 2:
        for i in range(len(chinese_chars)):
            # 单字（>=2字时才加）
            if len(chinese_chars) >= 2:
                tokens.append(chinese_chars[i])
            # 双字
            if i + 2 <= len(chinese_chars):
                tokens.append(''.join(chinese_chars[i:i+2]))

    # 4. 英文/数字词
    en_tokens = re.findall(r'[a-zA-Z0-9]+', clean.lower())
    tokens.extend(en_tokens)

    # 去重 + 去空 + 保留顺序
    seen = set()
    unique = []
    for t in tokens:
        if t and t not in seen:
            seen.add(t)
            unique.append(t)
    return unique


# ═══════════════════════════════════════════════════════
# 辅助函数
# ═══════════════════════════════════════════════════════

def _apply_df_filters(df: pd.DataFrame, conditions: dict) -> pd.DataFrame:
    """对 DataFrame 应用等值筛选条件"""
    result = df.copy()
    for col, val in conditions.items():
        if col.startswith("_"):
            continue  # 跳过特殊字段
        if col in result.columns and val:
            result = result[result[col] == val]
    return result


def _find_entity_text(entity_list: list, entity_id: str) -> str:
    """根据 ID 查找实体文本"""
    for item in entity_list:
        if item["id"] == entity_id:
            return item["text"]
    return ""


def _calc_match_score(text: str, keywords: list[str]) -> float:
    """计算文本与关键词的匹配分数"""
    if not keywords or not text:
        return 0.0
    text_lower = text.lower()
    hits = sum(1 for kw in keywords if kw and kw.lower() in text_lower)
    return hits / max(len(keywords), 1)


def _build_match_reason(row: dict, filters: dict) -> str:
    """构建匹配原因说明"""
    parts = []
    for col, val in filters.items():
        if col.startswith("_"):
            continue
        if col in row and str(row[col]) == str(val):
            parts.append(f"{col}={val}")
    return ", ".join(parts) if parts else "综合匹配"


def _type_label(entity_type: str) -> str:
    """英文实体类型 → 中文标签"""
    return {
        "customers": "客户", "deals": "商机",
        "contacts": "联系人", "tickets": "工单", "activities": "活动",
    }.get(entity_type, entity_type)


def _build_fallback_subtitle(entity_type: str, row: dict) -> str:
    """构建回退搜索的副标题"""
    if entity_type == "customers":
        return f"{row.get('行业','')} | {row.get('区域','')} | {row.get('状态','')}"
    elif entity_type == "deals":
        amt = row.get("金额", 0)
        return f"¥{amt:,} | {row.get('阶段','')} | {row.get('负责人','')}"
    elif entity_type == "contacts":
        return f"{row.get('职位','')} | {row.get('电话','')}"
    elif entity_type == "tickets":
        return f"{row.get('状态','')} | {row.get('优先级','')}"
    elif entity_type == "activities":
        date_str = str(row.get("日期", ""))[:10]
        return f"{row.get('类型','')} | {date_str}"
    return ""
