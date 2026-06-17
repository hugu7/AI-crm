"""
DeepSeek API 客户端 — 统一入口
兼容 OpenAI SDK 格式，通过文件读取 API Key
"""

import os
import re
import json
from openai import OpenAI

# ── API Key 读取 ──────────────────────────────────────

def _load_api_key() -> str:
    """从项目根目录的 deepseek_api_key.txt 读取 API Key"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(current_dir))
    key_file = os.path.join(project_root, "deepseek_api_key.txt")

    if not os.path.exists(key_file):
        raise FileNotFoundError(f"API Key file not found: {key_file}")

    # 以二进制模式读取，逐字节过滤非 ASCII
    with open(key_file, "rb") as f:
        raw_bytes = f.read()

    # 只保留 ASCII 可打印字符（空格到 ~，即 32-126）+ 换行
    clean = bytes(b for b in raw_bytes if 32 <= b <= 126 or b in (10, 13)).decode("ascii")

    # 提取 sk- 开头的 token（长度 5-80）
    m = re.search(r'sk-[a-zA-Z0-9]{5,80}', clean)
    if m:
        return m.group(0)

    raise ValueError(f"No valid API Key (sk-...) found in {key_file}")


# ── 客户端初始化（延迟加载） ──────────────────────────

_client = None

def _get_client() -> OpenAI:
    """获取或创建 DeepSeek 客户端（单例）"""
    global _client
    if _client is None:
        api_key = _load_api_key()
        _client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com",
        )
    return _client


# ── 公开 API ─────────────────────────────────────────

def call_deepseek(
    prompt: str,
    system_prompt: str = "你是一个专业的 AI CRM 系统助手。",
    model: str = "deepseek-v4-flash",
    temperature: float = 0.3,
    max_tokens: int = 2048,
) -> str:
    """
    调用 DeepSeek API，返回文本响应。

    Args:
        prompt: 用户提示词
        system_prompt: 系统提示词
        model: 模型名称（默认 deepseek-chat）
        temperature: 生成温度（0-1，越低越确定）
        max_tokens: 最大输出 token 数

    Returns:
        API 返回的文本内容
    """
    client = _get_client()

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        stream=False,
    )

    return response.choices[0].message.content


def call_deepseek_json(
    prompt: str,
    system_prompt: str = "你是一个专业的 AI CRM 系统助手。请始终以合法 JSON 格式输出结果。",
    model: str = "deepseek-v4-flash",
    temperature: float = 0.1,
    max_tokens: int = 2048,
) -> dict:
    """
    调用 DeepSeek API，返回解析后的 JSON 字典。

    Args:
        prompt: 用户提示词（应包含"以 JSON 格式输出"的要求）
        system_prompt: 系统提示词
        model: 模型名称
        temperature: 生成温度
        max_tokens: 最大输出 token 数

    Returns:
        解析后的 dict，解析失败时返回 {"raw": 原始文本, "error": "JSON parse failed"}
    """
    raw_text = call_deepseek(
        prompt=prompt,
        system_prompt=system_prompt,
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
    )

    # 尝试提取 JSON（处理 markdown 代码块包裹的情况）
    text = raw_text.strip()
    if text.startswith("```"):
        # 移除代码块标记
        lines = text.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "raw": raw_text,
            "error": "JSON parse failed",
        }


def check_api_status() -> dict:
    """
    检查 API 连接状态。

    Returns:
        {"ok": True/False, "message": str, "model": str}
    """
    try:
        _load_api_key()
        return {
            "ok": True,
            "message": "✅ DeepSeek API 已就绪",
            "model": "deepseek-v4-flash",
        }
    except FileNotFoundError as e:
        return {"ok": False, "message": str(e), "model": None}
    except ValueError as e:
        return {"ok": False, "message": str(e), "model": None}
