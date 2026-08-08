import pytest

from app.tts.base import TTSEngine
from app.tts.factory import get_tts_engine
from app.tts.piper_engine import PiperTTSEngine


def test_factory_returns_piper_engine(monkeypatch):
    get_tts_engine.cache_clear()
    monkeypatch.setattr(
        "app.tts.factory.settings.tts_engine",
        "piper",
    )
    monkeypatch.setattr(
        "app.tts.factory.settings.piper_model_path",
        "app/storage/models/piper/en_US-ryan-medium.onnx",
    )

    engine = get_tts_engine()

    assert isinstance(engine, PiperTTSEngine)
    assert isinstance(engine, TTSEngine)
    get_tts_engine.cache_clear()


def test_factory_rejects_unknown_engine(monkeypatch):
    get_tts_engine.cache_clear()
    monkeypatch.setattr(
        "app.tts.factory.settings.tts_engine",
        "coqui",
    )

    with pytest.raises(ValueError, match="Unsupported TTS engine"):
        get_tts_engine()

    get_tts_engine.cache_clear()
