"""Procedural ambient background music generator (offline, no API)."""

import wave
from pathlib import Path

import numpy as np

from app.models.background_music import BackgroundMusicStyle

NOTE_FREQS = {
    "C": 261.63,
    "D": 293.66,
    "E": 329.63,
    "F": 349.23,
    "G": 392.00,
    "A": 440.00,
    "B": 493.88,
    "Bb": 466.16,
    "C4": 261.63,
    "D4": 293.66,
    "E4": 329.63,
    "F4": 349.23,
    "G4": 392.00,
    "A4": 440.00,
    "B4": 493.88,
    "C3": 130.81,
    "D3": 146.83,
    "E3": 164.81,
    "F3": 174.61,
    "G3": 196.00,
    "A3": 220.00,
    "B3": 246.94,
}

STYLE_PROFILES: dict[BackgroundMusicStyle, dict] = {
    BackgroundMusicStyle.CALM: {
        "chords": [
            ("A3", "C4", "E4"),
            ("F3", "A3", "C4"),
            ("C3", "E3", "G3"),
            ("G3", "B3", "D4"),
        ],
        "chord_seconds": 12.0,
        "pulse_hz": 0.0,
        "brightness": 0.55,
    },
    BackgroundMusicStyle.UPBEAT: {
        "chords": [
            ("C3", "E3", "G3"),
            ("E3", "G3", "B3"),
            ("A3", "C4", "E4"),
            ("F3", "A3", "C4"),
        ],
        "chord_seconds": 8.0,
        "pulse_hz": 1.5,
        "brightness": 0.75,
    },
    BackgroundMusicStyle.CORPORATE: {
        "chords": [
            ("C3", "G3", "C4"),
            ("G3", "B3", "D4"),
            ("A3", "C4", "E4"),
            ("F3", "A3", "C4"),
        ],
        "chord_seconds": 10.0,
        "pulse_hz": 0.8,
        "brightness": 0.65,
    },
    BackgroundMusicStyle.CINEMATIC: {
        "chords": [
            ("D3", "F3", "A3"),
            ("Bb", "D4", "F4"),
            ("F3", "A3", "C4"),
            ("C3", "E3", "G3"),
        ],
        "chord_seconds": 14.0,
        "pulse_hz": 0.4,
        "brightness": 0.5,
    },
}


class BackgroundMusicGenerator:
    """Synthesizes soft ambient beds matched to tutorial duration."""

    def __init__(
            self,
            sample_rate: int = 22050,
            target_peak: float = 0.18,
    ):
        self.sample_rate = sample_rate
        self.target_peak = target_peak

    def generate(
            self,
            *,
            duration_seconds: float,
            style: BackgroundMusicStyle,
            output_path: Path,
            seed: int | None = None,
    ) -> float:
        duration_seconds = max(float(duration_seconds), 1.0)
        profile = STYLE_PROFILES[style]
        rng = np.random.default_rng(seed)

        total_samples = int(self.sample_rate * duration_seconds)
        timeline = np.linspace(
            0.0,
            duration_seconds,
            total_samples,
            endpoint=False,
        )
        audio = np.zeros(total_samples, dtype=np.float64)

        chord_seconds = float(profile["chord_seconds"])
        chords = profile["chords"]
        chord_count = max(int(np.ceil(duration_seconds / chord_seconds)), 1)

        for chord_index in range(chord_count):
            start_time = chord_index * chord_seconds
            end_time = min((chord_index + 1) * chord_seconds, duration_seconds)
            if end_time <= start_time:
                continue

            start_sample = int(start_time * self.sample_rate)
            end_sample = int(end_time * self.sample_rate)
            segment_time = timeline[start_sample:end_sample] - start_time
            segment_len = len(segment_time)
            if segment_len == 0:
                continue

            chord = chords[chord_index % len(chords)]
            segment = np.zeros(segment_len, dtype=np.float64)

            for note_name in chord:
                frequency = NOTE_FREQS[note_name]
                detune = rng.uniform(-0.4, 0.4)
                wave_primary = np.sin(
                    2 * np.pi * (frequency + detune) * segment_time
                )
                wave_harmonic = 0.35 * np.sin(
                    2 * np.pi * (frequency * 2 + detune) * segment_time
                )
                segment += wave_primary + wave_harmonic

            root_frequency = NOTE_FREQS[chord[0]]
            segment += 0.25 * np.sin(
                2 * np.pi * (root_frequency / 2) * segment_time
            )

            attack = min(1.5, chord_seconds * 0.2)
            release = min(2.0, chord_seconds * 0.25)
            envelope = np.ones(segment_len, dtype=np.float64)
            attack_samples = int(attack * self.sample_rate)
            release_samples = int(release * self.sample_rate)
            if attack_samples > 0:
                envelope[:attack_samples] = np.linspace(
                    0.0, 1.0, attack_samples
                )
            if release_samples > 0:
                envelope[-release_samples:] = np.linspace(
                    1.0, 0.0, release_samples
                )

            pulse_hz = float(profile["pulse_hz"])
            if pulse_hz > 0:
                pulse = 0.85 + 0.15 * np.sin(
                    2 * np.pi * pulse_hz * segment_time
                )
                envelope *= pulse

            brightness = float(profile["brightness"])
            noise = rng.normal(0.0, 1.0, segment_len)
            noise = np.convolve(noise, np.ones(128) / 128.0, mode="same")
            segment = segment * envelope
            segment += noise * brightness * 0.015

            segment /= max(len(chord), 1)
            audio[start_sample:end_sample] += segment

        fade_in_samples = int(min(2.0, duration_seconds * 0.05) * self.sample_rate)
        fade_out_samples = int(min(3.0, duration_seconds * 0.08) * self.sample_rate)
        if fade_in_samples > 0:
            audio[:fade_in_samples] *= np.linspace(
                0.0, 1.0, fade_in_samples
            )
        if fade_out_samples > 0:
            audio[-fade_out_samples:] *= np.linspace(
                1.0, 0.0, fade_out_samples
            )

        peak = np.max(np.abs(audio))
        if peak > 1e-8:
            audio = audio / peak * self.target_peak

        self._write_wav(output_path, audio)
        return round(duration_seconds, 3)

    def _write_wav(
            self,
            output_path: Path,
            audio: np.ndarray,
    ) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        pcm = np.clip(audio, -1.0, 1.0)
        pcm = (pcm * 32767.0).astype(np.int16)

        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self.sample_rate)
            wav_file.writeframes(pcm.tobytes())
