import wave
from pathlib import Path

from loguru import logger

from app.config.settings import settings
from app.tts.base import TTSEngine
from app.tts.text_chunker import pause_ms_for_chunk, split_for_tts


class PiperTTSEngine(TTSEngine):
    """Offline Piper TTS implementation."""

    def __init__(
            self,
            model_path: str,
            length_scale: float | None = None,
            noise_scale: float | None = None,
            volume: float | None = None,
            sentence_pause_ms: float | None = None,
            clause_pause_ms: float | None = None,
            comma_split_threshold: int | None = None,
    ):
        self.model_path = Path(model_path)
        self.length_scale = (
            length_scale
            if length_scale is not None
            else settings.tts_length_scale
        )
        self.noise_scale = (
            noise_scale
            if noise_scale is not None
            else settings.tts_noise_scale
        )
        self.volume = (
            volume if volume is not None else settings.tts_volume
        )
        self.sentence_pause_ms = (
            sentence_pause_ms
            if sentence_pause_ms is not None
            else settings.tts_sentence_pause_ms
        )
        self.clause_pause_ms = (
            clause_pause_ms
            if clause_pause_ms is not None
            else settings.tts_clause_pause_ms
        )
        self.comma_split_threshold = (
            comma_split_threshold
            if comma_split_threshold is not None
            else settings.tts_comma_split_threshold
        )
        self._voice = None

    def _load_voice(self):
        if self._voice is not None:
            return self._voice

        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Piper model not found: {self.model_path}. "
                "Download a voice with: "
                "python -m piper.download_voices en_US-ryan-medium "
                f"--data-dir {self.model_path.parent}"
            )

        from piper import PiperVoice

        logger.info(f"Loading Piper voice: {self.model_path}")
        self._voice = PiperVoice.load(str(self.model_path))
        return self._voice

    def synthesize(
            self,
            text: str,
            output_path: Path
    ) -> float:

        from piper.config import SynthesisConfig

        voice = self._load_voice()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        syn_config = SynthesisConfig(
            length_scale=self.length_scale,
            noise_scale=self.noise_scale,
            volume=self.volume,
            normalize_audio=True,
        )

        chunks = split_for_tts(
            text,
            comma_split_threshold=self.comma_split_threshold,
        )
        if not chunks:
            chunks = [text.strip()]

        logger.debug(
            f"Piper synthesize chunks={len(chunks)} "
            f"length_scale={self.length_scale} "
            f"sentence_pause_ms={self.sentence_pause_ms} "
            f"clause_pause_ms={self.clause_pause_ms}"
        )

        all_frames = b""
        sample_rate: int | None = None
        sample_width: int | None = None
        sample_channels: int = 1

        for index, chunk in enumerate(chunks):
            for audio_chunk in voice.synthesize(chunk, syn_config=syn_config):
                if sample_rate is None:
                    sample_rate = audio_chunk.sample_rate
                    sample_width = audio_chunk.sample_width
                    sample_channels = audio_chunk.sample_channels

                all_frames += audio_chunk.audio_int16_bytes

            if index < len(chunks) - 1 and sample_rate is not None:
                pause_ms = pause_ms_for_chunk(
                    chunk,
                    sentence_pause_ms=self.sentence_pause_ms,
                    clause_pause_ms=self.clause_pause_ms,
                )
                silence_samples = int(sample_rate * pause_ms / 1000.0)
                frame_size = sample_width * sample_channels
                all_frames += b"\x00" * silence_samples * frame_size

        if sample_rate is None or sample_width is None:
            raise ValueError("Piper produced no audio output")

        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(sample_channels)
            wav_file.setsampwidth(sample_width)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(all_frames)

        return self._wav_duration(output_path)

    def _wav_duration(
            self,
            path: Path
    ) -> float:

        with wave.open(str(path), "rb") as wav_file:
            frames = wav_file.getnframes()
            rate = wav_file.getframerate()

        if rate == 0:
            return 0.0

        return round(frames / float(rate), 3)
