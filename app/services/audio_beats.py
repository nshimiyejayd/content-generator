from __future__ import annotations

import wave
from pathlib import Path

import numpy as np


def detect_beat_times(
        audio_path: Path,
        *,
        max_beats: int = 32,
        min_interval_seconds: float = 0.4,
        hop_seconds: float = 0.02,
        start_pad: float = 0.35,
        end_pad: float = 0.45,
) -> list[float]:
    """Detect rhythmic onsets from a WAV using energy-flux peaking.

    Lightweight alternative to librosa — good enough for speech/music cuts.
    """

    samples, sample_rate = _read_mono_wav(audio_path)
    if samples.size == 0 or sample_rate <= 0:
        return []

    duration = samples.size / float(sample_rate)
    hop = max(1, int(sample_rate * hop_seconds))
    window = max(hop * 2, int(sample_rate * 0.04))

    if samples.size < window:
        return []

    # Frame energy
    energies: list[float] = []
    times: list[float] = []
    for start in range(0, samples.size - window, hop):
        frame = samples[start: start + window]
        energies.append(float(np.sqrt(np.mean(frame * frame)) + 1e-9))
        times.append((start + window / 2) / sample_rate)

    if len(energies) < 8:
        return []

    energy = np.asarray(energies, dtype=np.float64)
    # Spectral-ish flux proxy: positive energy derivative
    flux = np.diff(energy, prepend=energy[0])
    flux = np.maximum(flux, 0.0)

    # Normalize and threshold
    median = float(np.median(flux))
    std = float(np.std(flux))
    threshold = median + 1.25 * std
    min_hop_frames = max(1, int(min_interval_seconds / hop_seconds))

    peak_indices: list[int] = []
    last = -min_hop_frames
    for index in range(1, len(flux) - 1):
        if flux[index] < threshold:
            continue
        if not (flux[index] >= flux[index - 1] and flux[index] >= flux[index + 1]):
            continue
        if index - last < min_hop_frames:
            # Keep the stronger peak
            if peak_indices and flux[index] > flux[peak_indices[-1]]:
                peak_indices[-1] = index
                last = index
            continue
        peak_indices.append(index)
        last = index

    beats = [
        times[index]
        for index in peak_indices
        if start_pad <= times[index] <= max(duration - end_pad, start_pad)
    ]

    if len(beats) <= max_beats:
        return beats

    # Keep strongest peaks when too many
    scored = sorted(
        ((flux[peak_indices[i]], beats[i]) for i in range(len(beats))),
        reverse=True,
    )
    chosen = sorted(time for _, time in scored[:max_beats])
    return chosen


def pick_cut_times(
        beats: list[float],
        *,
        duration: float,
        cut_count: int,
) -> list[float]:
    """Pick cut_count interior cut timestamps from beats (or even spacing)."""

    if cut_count <= 0 or duration <= 0:
        return []

    usable = [beat for beat in beats if 0.2 < beat < duration - 0.2]
    if len(usable) >= cut_count:
        # Spread selections across the beat list
        indices = np.linspace(0, len(usable) - 1, cut_count)
        return [float(usable[int(round(index))]) for index in indices]

    # Fallback: even spacing
    step = duration / (cut_count + 1)
    return [round(step * (index + 1), 3) for index in range(cut_count)]


def segment_durations_from_cuts(
        duration: float,
        cut_times: list[float],
) -> list[float]:
    """Convert absolute cut times into ordered positive segment durations."""

    points = [0.0, *sorted(cut_times), duration]
    segments: list[float] = []
    for start, end in zip(points, points[1:]):
        length = max(end - start, 0.05)
        segments.append(round(length, 3))

    # Correct floating drift so sum matches duration
    drift = duration - sum(segments)
    if segments:
        segments[-1] = round(max(segments[-1] + drift, 0.05), 3)
    return segments


def _read_mono_wav(path: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path), "rb") as wav_file:
        channels = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        sample_rate = wav_file.getframerate()
        frames = wav_file.readframes(wav_file.getnframes())

    if sample_width == 2:
        data = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
        data /= 32768.0
    elif sample_width == 1:
        data = np.frombuffer(frames, dtype=np.uint8).astype(np.float32)
        data = (data - 128.0) / 128.0
    else:
        data = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
        data /= 32768.0

    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)

    return data, sample_rate
