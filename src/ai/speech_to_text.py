"""
语音转文字 — Speech to Text 🎤
FFmpeg 音频预处理 + Whisper base 模型转录
"""

import subprocess
import tempfile
import os
import warnings


# ── Whisper 模型（延迟加载，只加载一次）───────────────

_model = None
MODEL_NAME = "base"  # base 模型 ~145MB，中文效果尚可，速度较快


def _get_whisper_model():
    """获取或加载 Whisper 模型（单例延迟加载）"""
    global _model
    if _model is None:
        import whisper
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _model = whisper.load_model(MODEL_NAME)
    return _model


# ═══════════════════════════════════════════════════════
# FFmpeg 音频预处理
# ═══════════════════════════════════════════════════════

def _check_ffmpeg() -> bool:
    """检查 FFmpeg 是否可用"""
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=True,
        )
        return True
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False


def _check_whisper_available() -> bool:
    """检查 Whisper 是否可导入"""
    try:
        import whisper
        return True
    except ImportError:
        return False


def extract_audio_with_ffmpeg(file_bytes: bytes, filename: str) -> bytes | None:
    """
    使用 FFmpeg 将任意音视频文件转换为 16kHz 单声道 WAV。

    Args:
        file_bytes: 原始文件字节
        filename: 原始文件名（用于判断格式）

    Returns:
        转换后的 16kHz mono WAV 字节，失败返回 None
    """
    if not _check_ffmpeg():
        return None

    # 写入临时文件
    ext = os.path.splitext(filename)[1] or ".audio"
    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp_in:
        tmp_in.write(file_bytes)
        tmp_in_path = tmp_in.name

    # 输出临时文件
    tmp_out_path = tempfile.mktemp(suffix=".wav")

    try:
        result = subprocess.run(
            [
                "ffmpeg", "-y", "-i", tmp_in_path,
                "-ar", "16000",          # 16kHz 采样率
                "-ac", "1",              # 单声道
                "-sample_fmt", "s16",    # 16-bit PCM
                "-f", "wav",             # WAV 格式
                "-loglevel", "error",    # 只输出错误
                tmp_out_path,
            ],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=120,  # 最长 2 分钟
        )

        if result.returncode != 0:
            return None

        # 读取输出
        with open(tmp_out_path, "rb") as f:
            return f.read()

    except (subprocess.TimeoutExpired, Exception):
        return None
    finally:
        # 清理临时文件
        for p in [tmp_in_path, tmp_out_path]:
            try:
                os.unlink(p)
            except OSError:
                pass


# ═══════════════════════════════════════════════════════
# Whisper 语音识别
# ═══════════════════════════════════════════════════════

def transcribe_audio(audio_bytes: bytes) -> dict:
    """
    使用 Whisper 将音频转录为文字。

    Args:
        audio_bytes: 16kHz mono WAV 音频字节

    Returns:
        {"text": str, "language": str, "segments": list, "success": bool, "error": str}
    """
    if not _check_whisper_available():
        return {
            "success": False,
            "text": "",
            "error": "Whisper 未安装。请运行: pip install openai-whisper",
        }

    # 写入临时 WAV 文件
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        model = _get_whisper_model()
        result = model.transcribe(
            tmp_path,
            language="zh",           # 指定中文，提升准确率
            task="transcribe",
            verbose=False,
        )
        return {
            "success": True,
            "text": result.get("text", "").strip(),
            "language": result.get("language", "zh"),
            "segments": result.get("segments", []),
            "error": "",
        }
    except Exception as e:
        return {
            "success": False,
            "text": "",
            "error": f"语音识别失败: {str(e)[:200]}",
        }
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


# ═══════════════════════════════════════════════════════
# 主入口
# ═══════════════════════════════════════════════════════

def process_audio_file(file_bytes: bytes, filename: str) -> dict:
    """
    处理上传的音频/视频文件，返回转录文字。

    流水线：原始文件 → FFmpeg(转16kHz WAV) → Whisper(转录) → 文字

    Args:
        file_bytes: 上传文件字节
        filename: 原始文件名

    Returns:
        {
            "success": bool,
            "text": str,             # 转录文字
            "language": str,         # 识别语言
            "duration_seconds": float,  # 音频时长
            "method": str,           # 处理方式描述
            "error": str,            # 错误信息
        }
    """
    # 检查依赖
    ffmpeg_ok = _check_ffmpeg()
    whisper_ok = _check_whisper_available()

    if not whisper_ok:
        return {
            "success": False,
            "text": "",
            "language": "",
            "duration_seconds": 0,
            "method": "",
            "error": "Whisper 语音识别库未安装。请运行: pip install openai-whisper",
        }

    if not ffmpeg_ok:
        return {
            "success": False,
            "text": "",
            "language": "",
            "duration_seconds": 0,
            "method": "",
            "error": "FFmpeg 未安装。请安装 FFmpeg 并确保在系统 PATH 中。",
        }

    # Step 1: FFmpeg 预处理
    audio_bytes = extract_audio_with_ffmpeg(file_bytes, filename)
    if audio_bytes is None:
        return {
            "success": False,
            "text": "",
            "language": "",
            "duration_seconds": 0,
            "method": "",
            "error": "FFmpeg 音频提取失败。文件可能已损坏或格式不支持。",
        }

    # Step 2: Whisper 转录
    result = transcribe_audio(audio_bytes)

    # 计算音频时长
    duration = 0.0
    if result["success"] and result.get("segments"):
        try:
            duration = result["segments"][-1].get("end", 0)
        except (IndexError, AttributeError):
            pass

    return {
        "success": result["success"],
        "text": result.get("text", ""),
        "language": result.get("language", "zh"),
        "duration_seconds": round(duration, 1),
        "method": f"FFmpeg 预处理 → Whisper {MODEL_NAME} 模型转录",
        "error": result.get("error", ""),
    }


def is_audio_supported(filename: str) -> bool:
    """判断文件扩展名是否为支持的音频/视频格式"""
    supported = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac",
                 ".wma", ".opus", ".mp4", ".webm", ".mov", ".avi", ".mkv"}
    ext = os.path.splitext(filename)[1].lower()
    return ext in supported
