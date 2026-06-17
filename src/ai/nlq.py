"""
自然语言查数据 — NLQ (Natural Language Query) 🤖
使用 DeepSeek API 将自然语言转换为 pandas 查询 + Plotly 图表
"""

import pandas as pd
import streamlit as st
from src.ai.deepseek_client import call_deepseek

# ── 系统提示词 ────────────────────────────────────────

NLQ_SYSTEM_PROMPT = """你是一个数据分析助手。用户用自然语言提问，你需要将其转换为 Python pandas 代码来分析数据。

系统中有以下 DataFrame 可用（变量名即表名）：
- customers_df: 客户表（客户ID, 公司名称, 行业, 员工规模, 区域, 状态, 创建日期, 最后跟进）
- deals_df: 商机表（商机ID, 商机名称, 关联客户ID, 金额, 阶段, 预计成交日, 负责人, 成交概率）
- contacts_df: 联系人表（联系人ID, 姓名, 职位, 所属客户ID, 电话, 邮箱, 是否决策人）
- activities_df: 活动表（活动ID, 类型, 摘要, 关联客户ID, 执行人, 日期）
- tickets_df: 工单表（工单ID, 标题, 内容, 关联客户ID, 状态, 优先级, 处理人）

请以以下 JSON 格式输出（必须是合法 JSON）：
{
  "code": "单行 pandas 查询代码，结果存入 result 变量",
  "chart_type": "bar / line / pie / none",
  "chart_title": "图表标题（如需图表）",
  "conclusion": "一句话数据分析结论（30字以内）",
  "explanation": "对查询逻辑的简要说明"
}

代码规范：
- 使用单行代码，不要换行
- 结果保存在 result 变量中
- result 应为 DataFrame 或标量值
- 如果需要分组聚合，使用 .groupby().agg()
- 如果需要筛选，使用布尔索引
- 日期比较请用字符串格式 'YYYY-MM-DD'
- 示例：result = customers_df[customers_df['区域']=='华东'].shape[0]"""


# ── 查询执行函数 ──────────────────────────────────────

def execute_nlq(query: str, customers_df: pd.DataFrame, deals_df: pd.DataFrame,
                contacts_df: pd.DataFrame, activities_df: pd.DataFrame,
                tickets_df: pd.DataFrame) -> dict:
    """
    执行自然语言数据查询。

    Args:
        query: 用户自然语言问题
        customers_df, deals_df, contacts_df, activities_df, tickets_df: 数据表

    Returns:
        {
            "success": bool,
            "result": 查询结果 (DataFrame / scalar),
            "chart_type": str,
            "chart_title": str,
            "conclusion": str,
            "explanation": str,
            "error": str (如有)
        }
    """
    # 构建数据 Schema 描述
    schema_desc = f"""customers_df 列: {list(customers_df.columns)}
deals_df 列: {list(deals_df.columns)}
contacts_df 列: {list(contacts_df.columns)}
activities_df 列: {list(activities_df.columns)}
tickets_df 列: {list(tickets_df.columns)}

数据样本（前2行）：
customers: {customers_df[['公司名称', '行业', '区域']].head(2).to_dict('records')}
deals: {deals_df[['商机名称', '金额', '阶段']].head(2).to_dict('records')}"""

    prompt = f"""用户问题：{query}

数据 Schema：
{schema_desc}

请生成 pandas 查询代码。"""

    try:
        # 先用 call_deepseek 获取原始响应，再解析 JSON
        raw = call_deepseek(
            prompt=prompt,
            system_prompt=NLQ_SYSTEM_PROMPT,
            temperature=0.1,
            max_tokens=512,
        )

        # 解析 JSON（处理可能的 markdown 包裹）
        import json
        text = raw.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            lines = [l for l in lines if not l.startswith("```")]
            text = "\n".join(lines)

        plan = json.loads(text)

        # 执行代码
        code = plan.get("code", "")
        local_vars = {
            "customers_df": customers_df,
            "deals_df": deals_df,
            "contacts_df": contacts_df,
            "activities_df": activities_df,
            "tickets_df": tickets_df,
            "pd": pd,
        }

        exec(code, {}, local_vars)
        result = local_vars.get("result", "无结果")

        return {
            "success": True,
            "result": result,
            "chart_type": plan.get("chart_type", "none"),
            "chart_title": plan.get("chart_title", ""),
            "conclusion": plan.get("conclusion", ""),
            "explanation": plan.get("explanation", ""),
        }

    except json.JSONDecodeError:
        return {
            "success": False,
            "error": "AI 返回格式异常，请稍后重试",
        }
    except Exception as e:
        return {
            "success": False,
            "error": f"查询执行失败：{str(e)[:100]}",
        }


# ── 示例问题 ──────────────────────────────────────────

SAMPLE_QUESTIONS = [
    "华东区有多少客户？",
    "各区域的客户数量对比",
    "本月成交总金额是多少？",
    "哪个销售负责的商机最多？",
    "商机在不同阶段的分布情况",
    "哪个行业的客户最多？",
    "最近30天新增了多少客户？",
    "金额最大的5个商机是哪些？",
    "各状态的客户数量",
    "哪个区域的平均商机金额最高？",
]
