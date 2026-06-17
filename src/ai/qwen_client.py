"""
Qwen API 客户端 — 阿里云百炼（OpenAI 兼容）
用于图像识别等视觉任务
"""

import os
import re
from openai import OpenAI

# ── Qwen 默认配置 ─────────────────────────────────────

QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
QWEN_VISION_MODEL = "qwen-vl-max"


# ── API Key 读取 ──────────────────────────────────────

def _load_qwen_key() -> str:
    """从项目根目录的 qwen_api_key.txt 读取 Qwen API Key"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(current_dir))
    key_file = os.path.join(project_root, "qwen_api_key.txt")

    if not os.path.exists(key_file):
        raise FileNotFoundError(f"Qwen API Key file not found: {key_file}")

    with open(key_file, "rb") as f:
        raw_bytes = f.read()

    clean = bytes(b for b in raw_bytes if 32 <= b <= 126 or b in (10, 13)).decode("ascii")
    m = re.search(r'sk-[a-zA-Z0-9._-]{5,200}', clean)
    if m:
        return m.group(0)

    raise ValueError(f"No valid API Key (sk-...) found in {key_file}")


# ── 客户端（延迟加载） ─────────────────────────────────

_client = None

def _get_client() -> OpenAI:
    global _client
    if _client is None:
        api_key = _load_qwen_key()
        _client = OpenAI(api_key=api_key, base_url=QWEN_BASE_URL)
    return _client


# ── 视觉识别 ──────────────────────────────────────────

def vision_chat(image_base64: str, prompt: str, model: str = None) -> str:
    """
    调用 Qwen 视觉模型识别图片。

    Args:
        image_base64: 图片的 base64 编码字符串
        prompt: 提示词
        model: 模型名称（默认 qwen-vl-max）

    Returns:
        模型返回的文本
    """
    client = _get_client()
    model = model or QWEN_VISION_MODEL

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}},
                {"type": "text", "text": prompt},
            ],
        }
    ]

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        stream=False,
    )

    return response.choices[0].message.content


def vision_chat_multi(images_base64: list[str], prompt: str, model: str = None) -> str:
    """
    调用 Qwen 视觉模型识别多张图片（如 PDF 多页渲染）。

    Args:
        images_base64: 多张图片的 base64 编码字符串列表
        prompt: 提示词
        model: 模型名称（默认 qwen-vl-max）

    Returns:
        模型返回的文本
    """
    client = _get_client()
    model = model or QWEN_VISION_MODEL

    content_parts = []
    for img_b64 in images_base64:
        content_parts.append({
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{img_b64}"},
        })
    content_parts.append({"type": "text", "text": prompt})

    messages = [{"role": "user", "content": content_parts}]

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        stream=False,
    )

    return response.choices[0].message.content


def check_qwen_status() -> dict:
    """检查 Qwen API 连接状态"""
    try:
        key = _load_qwen_key()
        import sys
        print(f"[Qwen] Key loaded: {key[:15]}...", file=sys.stderr, flush=True)
        return {"ok": True, "message": "Qwen API connected", "model": QWEN_VISION_MODEL}
    except Exception as e:
        print(f"[Qwen] Error: {e}", file=sys.stderr, flush=True)
        return {"ok": False, "message": str(e)[:80], "model": None}
