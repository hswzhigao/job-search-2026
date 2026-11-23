"""服务器端自然人声合成（edge-tts），带磁盘缓存。

音色 key 与前端下拉保持一致；缓存按 (voice, rate, text) 哈希落盘，
重复播放同一题不再请求微软接口。
"""
import asyncio
import hashlib
import os
from pathlib import Path

VOICES = {
    "yunxi": "zh-CN-YunxiNeural",      # 男 · 自然讲解（默认，最像老师上课）
    "yunjian": "zh-CN-YunjianNeural",  # 男 · 活力
    "xiaoxiao": "zh-CN-XiaoxiaoNeural",  # 女 · 温暖
    "yunyang": "zh-CN-YunyangNeural",  # 男 · 播音腔
}

CACHE_DIR = Path(os.environ.get("TTS_CACHE_DIR", "./tts-cache"))
MAX_TEXT = 1000


def _rate_str(rate_pct: int) -> str:
    return f"+{rate_pct}%" if rate_pct >= 0 else f"{rate_pct}%"


async def synth(text: str, voice_key: str = "yunxi", rate_pct: int = 0, *, cache: bool = True) -> bytes:
    import edge_tts

    voice = VOICES.get(voice_key, VOICES["yunxi"])
    if cache:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha1(f"{voice}|{rate_pct}|{text}".encode()).hexdigest()
        path = CACHE_DIR / f"{key}.mp3"
        if path.exists() and path.stat().st_size > 0:
            return path.read_bytes()

    communicate = edge_tts.Communicate(text[:MAX_TEXT], voice, rate=_rate_str(rate_pct))
    buf = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.extend(chunk["data"])
    if not buf:
        raise RuntimeError("tts produced no audio")
    audio = bytes(buf)
    if cache:
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(audio)
        tmp.replace(path)
    return audio
