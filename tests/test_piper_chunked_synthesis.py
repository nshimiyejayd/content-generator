import wave
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest
from piper.voice import AudioChunk

from app.tts.piper_engine import PiperTTSEngine


def _audio_chunk(
        *,
        sample_rate: int = 22050,
        num_samples: int = 1000,
) -> AudioChunk:
    audio = np.zeros(num_samples, dtype=np.float32)
    return AudioChunk(
        sample_rate=sample_rate,
        sample_width=2,
        sample_channels=1,
        audio_float_array=audio,
        phonemes=[],
        phoneme_ids=[],
    )


def test_piper_engine_inserts_pauses_between_chunks(
        tmp_path: Path,
        monkeypatch,
):
    engine = PiperTTSEngine(
        model_path="fake.onnx",
        sentence_pause_ms=400,
        clause_pause_ms=250,
        comma_split_threshold=2,
    )

    voice = MagicMock()
    voice.synthesize.side_effect = [
        [_audio_chunk(num_samples=1000)],
        [_audio_chunk(num_samples=2000)],
        [_audio_chunk(num_samples=1500)],
        [_audio_chunk(num_samples=1200)],
    ]
    monkeypatch.setattr(engine, "_load_voice", lambda: voice)

    text = (
        "Over the next twenty minutes, I'll walk you through problems, "
        "concrete workflows, and responsible adoption."
    )
    output_path = tmp_path / "scene.wav"
    duration = engine.synthesize(text, output_path)

    assert voice.synthesize.call_count == 4

    with wave.open(str(output_path), "rb") as wav_file:
        frames = wav_file.getnframes()
        rate = wav_file.getframerate()

    expected_frames = 1000 + 2000 + 1500 + 1200
    expected_frames += int(rate * 0.25) * 3

    assert frames == expected_frames
    assert duration == pytest.approx(frames / rate, rel=1e-3)
