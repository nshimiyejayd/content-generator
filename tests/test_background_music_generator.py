import wave
from pathlib import Path

import numpy as np

from app.models.background_music import BackgroundMusicStyle
from app.services.background_music_generator import BackgroundMusicGenerator


def test_generate_creates_wav_with_expected_duration(tmp_path: Path):
    generator = BackgroundMusicGenerator(sample_rate=22050)
    output_path = tmp_path / "background.wav"

    duration = generator.generate(
        duration_seconds=5.0,
        style=BackgroundMusicStyle.CALM,
        output_path=output_path,
        seed=42,
    )

    assert output_path.exists()
    assert duration == 5.0

    with wave.open(str(output_path), "rb") as wav_file:
        frames = wav_file.getnframes()
        rate = wav_file.getframerate()
        channels = wav_file.getnchannels()

    assert rate == 22050
    assert channels == 1
    assert frames == int(5.0 * 22050)


def test_generate_styles_produce_different_audio(tmp_path: Path):
    generator = BackgroundMusicGenerator(sample_rate=22050)
    outputs = {}

    for style in BackgroundMusicStyle:
        path = tmp_path / f"{style.value}.wav"
        generator.generate(
            duration_seconds=3.0,
            style=style,
            output_path=path,
            seed=123,
        )
        with wave.open(str(path), "rb") as wav_file:
            pcm = np.frombuffer(
                wav_file.readframes(wav_file.getnframes()),
                dtype=np.int16,
            )
        outputs[style.value] = pcm

    assert not np.array_equal(outputs["calm"], outputs["upbeat"])
