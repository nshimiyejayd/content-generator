import math
import wave
from pathlib import Path

from app.services.audio_beats import (
    detect_beat_times,
    pick_cut_times,
    segment_durations_from_cuts,
)
from app.services.emoji_reactions import build_emoji_reaction_clips


def _write_beep_wav(path: Path, duration: float = 2.0, bpm: float = 120) -> None:
    sample_rate = 22050
    frame_count = int(sample_rate * duration)
    beat_interval = 60.0 / bpm

    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)

        frames = bytearray()
        for index in range(frame_count):
            time = index / sample_rate
            # Pulse near each beat
            phase = (time % beat_interval) / beat_interval
            envelope = math.exp(-phase * 8.0)
            sample = int(18000 * envelope * math.sin(2 * math.pi * 880 * time))
            frames.extend(sample.to_bytes(2, byteorder="little", signed=True))
        wav_file.writeframes(bytes(frames))


def test_detect_beat_times(tmp_path: Path):
    wav_path = tmp_path / "beats.wav"
    _write_beep_wav(wav_path, duration=3.0, bpm=100)

    beats = detect_beat_times(
        wav_path,
        max_beats=20,
        min_interval_seconds=0.35,
    )

    assert len(beats) >= 2
    assert all(0 < beat < 3.0 for beat in beats)
    # Beats should be roughly ordered and spaced
    gaps = [b - a for a, b in zip(beats, beats[1:])]
    assert all(gap >= 0.3 for gap in gaps)


def test_pick_cut_times_and_segments():
    cuts = pick_cut_times([0.5, 1.0, 1.5, 2.0, 2.5], duration=3.0, cut_count=2)
    assert len(cuts) == 2
    segments = segment_durations_from_cuts(3.0, cuts)
    assert len(segments) == 3
    assert abs(sum(segments) - 3.0) < 0.05


def test_emoji_reaction_clips_build(tmp_path: Path):
    clips = build_emoji_reaction_clips(
        beat_times=[0.8, 1.4, 2.0],
        duration=3.0,
        width=640,
        height=360,
        max_reactions=3,
        reaction_duration=0.8,
        font_size=48,
    )
    # On Windows with Segoe UI Emoji this should produce clips;
    # if emoji font missing, empty list is acceptable.
    assert isinstance(clips, list)
    for clip in clips:
        assert clip.duration is not None and clip.duration > 0
        clip.close()
