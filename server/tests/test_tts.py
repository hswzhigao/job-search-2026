import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import tts as tts_mod


class FakeCommunicate:
    calls = []

    def __init__(self, text, voice, rate=""):
        FakeCommunicate.calls.append((text, voice, rate))
        self._text = text

    async def stream(self):
        yield {"type": "audio", "data": b"fake-mp3-" + self._text.encode()[:20]}
        yield {"type": "WordBoundary", "text": "x"}  # 非音频块应被忽略


def test_synth_writes_cache(tmp_path, monkeypatch):
    FakeCommunicate.calls = []
    monkeypatch.setattr(tts_mod, "CACHE_DIR", tmp_path)
    import edge_tts

    monkeypatch.setattr(edge_tts, "Communicate", FakeCommunicate)
    audio = asyncio.run(tts_mod.synth("第一题，HashMap。", "yunxi", 10))
    assert audio.startswith(b"fake-mp3-")
    assert FakeCommunicate.calls[0][1] == "zh-CN-YunxiNeural"
    assert FakeCommunicate.calls[0][2] == "+10%"
    # 第二次命中缓存，不再调用接口
    again = asyncio.run(tts_mod.synth("第一题，HashMap。", "yunxi", 10))
    assert again == audio and len(FakeCommunicate.calls) == 1
    assert len(list(tmp_path.glob("*.mp3"))) == 1


def test_synth_negative_rate(tmp_path, monkeypatch):
    FakeCommunicate.calls = []
    monkeypatch.setattr(tts_mod, "CACHE_DIR", tmp_path)
    import edge_tts

    monkeypatch.setattr(edge_tts, "Communicate", FakeCommunicate)
    asyncio.run(tts_mod.synth("慢一点", "xiaoxiao", -20))
    assert FakeCommunicate.calls[0][1] == "zh-CN-XiaoxiaoNeural"
    assert FakeCommunicate.calls[0][2] == "-20%"


def test_synth_no_audio_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(tts_mod, "CACHE_DIR", tmp_path)
    import edge_tts

    class Empty:
        def __init__(self, *a, **kw):
            pass

        async def stream(self):
            yield {"type": "WordBoundary", "text": "x"}

    monkeypatch.setattr(edge_tts, "Communicate", Empty)
    try:
        asyncio.run(tts_mod.synth("空音频", "yunxi", 0))
        assert False, "should raise"
    except RuntimeError as e:
        assert "no audio" in str(e)


def test_interview_speech_does_not_cache_audio(client, tmp_path, monkeypatch):
    import edge_tts

    monkeypatch.setattr(tts_mod, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(edge_tts, "Communicate", FakeCommunicate)
    result = client.post("/api/tts", json={"text": "项目回答讲解。", "cache": False})
    assert result.status_code == 200
    assert result.headers["Cache-Control"] == "no-store"
    assert result.content.startswith(b"fake-mp3-")
    assert not list(tmp_path.iterdir())
