"""
名片/文档结构化提取 — OCR + NLP 🤖
- 图片识别：通过阿里云百炼 Qwen 视觉模型 (qwen-vl-max)
- 结构化提取：通过 DeepSeek API 输出 JSON
- 降级方案：预置示例文本 → DeepSeek 推断
"""

import base64
from src.ai.qwen_client import vision_chat
from src.ai.deepseek_client import call_deepseek_json

# ── 结构化提取系统提示词 ────────────────────────────────

OCR_SYSTEM_PROMPT = """你是一个专业的名片/文档信息提取 AI。根据 OCR 识别出的原始文字，提取结构化信息。

请始终以 JSON 格式输出：
{
  "姓名": "提取的姓名",
  "职位": "职位/职称",
  "电话": "电话号码",
  "邮箱": "电子邮箱",
  "公司名称": "公司名称",
  "地址": "公司地址",
  "其他字段": {},
  "文档类型": "名片 或 合同 或 其他",
  "关键摘要": "如为合同，提取关键条款摘要（50字以内）",
  "置信度": "高 或 中 或 低"
}
如果某个字段无法提取，设为空字符串 ""。确保 JSON 合法。"""


# ── 图片 OCR（Qwen 视觉模型） ──────────────────────────

def ocr_image(image_data: bytes, filename: str = "") -> str:
    """
    使用 Qwen 视觉模型识别图片中的文字。

    Args:
        image_data: 图片文件的字节数据
        filename: 原始文件名

    Returns:
        识别出的原始文本
    """
    image_b64 = base64.b64encode(image_data).decode("ascii")

    prompt = f"""请仔细观察并识别这张图片中的所有文字内容。
如果是名片，请提取：姓名、职位、公司名称、电话、邮箱、地址。
如果是合同或文档，请提取所有关键条款和内容。
文件名：{filename}
请完整输出你能看到的所有文字信息。"""

    return vision_chat(image_b64, prompt)


# ── 降级模式 ──────────────────────────────────────────

def extract_from_filename(filename: str) -> str:
    """从文件名生成基本描述（无 OCR 可用时的降级方案）"""
    name_hint = filename.rsplit(".", 1)[0] if "." in filename else filename
    return f"文件：{filename}（{name_hint} 相关文档，请进行结构化信息提取）"


# ── 结构化提取（DeepSeek） ──────────────────────────────

def extract_from_raw_text(raw_text: str, filename: str = "") -> dict:
    """将 OCR/原始文本通过 DeepSeek 转换为结构化 JSON"""
    prompt = f"""请从以下识别文本中提取名片/文档结构化信息。

文件名：{filename}
识别文本：
{raw_text}

请提取所有可见字段，无法确定的设为空字符串。"""

    result = call_deepseek_json(
        prompt=prompt,
        system_prompt=OCR_SYSTEM_PROMPT,
        temperature=0.1,
        max_tokens=1024,
    )
    return _normalize_result(result)


# ── 主入口 ────────────────────────────────────────────

def extract_business_card(file_description: str = "", image_data: bytes = None, filename: str = "") -> dict:
    """
    [已弃用] 请优先使用 src.ai.document_processor.process_document()

    保留此函数以兼容现有调用方（pages/2_👥_customers.py）。
    内部转发到新的 document_processor 模块。
    """
    from src.ai.document_processor import process_document, extract_from_raw_text, _fallback_result

    if image_data:
        return process_document(image_data, filename, mime_type="image/jpeg")
    elif file_description:
        result = extract_from_raw_text(file_description, filename, "text")
        result["格式类型"] = "text"
        result["提取方式"] = "预置示例 → DeepSeek"
        result.setdefault("错误信息", "")
        return result
    else:
        return _fallback_result(filename or "unknown", "text", "无文件数据，仅文件名降级")


def _parse(raw_text: str, filename: str) -> dict:
    return extract_from_raw_text(raw_text, filename)


def extract_from_text(text: str) -> dict:
    """从纯文本中提取名片/文档信息（无需图片）"""
    result = call_deepseek_json(
        prompt=f"请从以下文本中提取名片/文档信息：\n\n{text}",
        system_prompt=OCR_SYSTEM_PROMPT,
        temperature=0.1,
        max_tokens=1024,
    )
    return _normalize_result(result)


def _normalize_result(raw: dict) -> dict:
    defaults = {"姓名": "", "职位": "", "电话": "", "邮箱": "", "公司名称": "",
                "地址": "", "其他字段": {}, "文档类型": "名片", "关键摘要": "", "置信度": "中"}
    if "error" in raw:
        return {**defaults, "置信度": "低", "关键摘要": "提取失败，使用默认演示数据"}
    for k, v in defaults.items():
        if k not in raw or raw[k] is None:
            raw[k] = v
    return raw


