import asyncio
import json
import wave
from pathlib import Path

from loguru import logger

from app.config.settings import settings
from app.models.background_music import (
    BackgroundMusicResult,
    BackgroundMusicStyle,
)
from app.models.tutorial import Tutorial
from app.services.background_music_generator import BackgroundMusicGenerator
from app.services.background_music_mixer import BackgroundMusicMixer
from app.services.storage_service import StorageService


class BackgroundMusicService:
    """Generates and optionally mixes ambient background music."""

    def __init__(
            self,
            storage: StorageService | None = None,
            generator: BackgroundMusicGenerator | None = None,
            mixer: BackgroundMusicMixer | None = None,
    ):
        self.storage = storage or StorageService()
        self.generator = generator or BackgroundMusicGenerator()
        self.mixer = mixer or BackgroundMusicMixer()

    async def generate_for_tutorial(
            self,
            tutorial: Tutorial,
            *,
            force: bool = False,
            style: BackgroundMusicStyle | None = None,
            volume: float | None = None,
    ) -> BackgroundMusicResult:
        selected_style = style or BackgroundMusicStyle(
            settings.background_music_style
        )
        selected_volume = (
            volume
            if volume is not None
            else settings.background_music_volume
        )
        output_path = self.storage.get_background_music_path(tutorial.id)

        if output_path.exists() and not force:
            duration = self._wav_duration(output_path)
            logger.info(
                f"Reusing background music for {tutorial.id}: {output_path}"
            )
            return BackgroundMusicResult(
                tutorial_id=tutorial.id,
                audio_path=str(output_path),
                duration_seconds=duration,
                style=selected_style,
                volume=selected_volume,
                status="success",
            )

        try:
            duration_seconds = self._resolve_duration_seconds(tutorial)
            logger.info(
                f"Generating {selected_style.value} background music for "
                f"{tutorial.id} ({duration_seconds:.1f}s)"
            )
            actual_duration = await asyncio.to_thread(
                self.generator.generate,
                duration_seconds=duration_seconds,
                style=selected_style,
                output_path=output_path,
                seed=self._seed_from_tutorial_id(tutorial.id),
            )
            result = BackgroundMusicResult(
                tutorial_id=tutorial.id,
                audio_path=str(output_path),
                duration_seconds=actual_duration,
                style=selected_style,
                volume=selected_volume,
                status="success",
            )
            self.storage.save_background_music_manifest(result)
            return result
        except Exception as exc:
            logger.error(
                f"Background music generation failed for {tutorial.id}: {exc}"
            )
            if output_path.exists():
                output_path.unlink(missing_ok=True)
            return BackgroundMusicResult(
                tutorial_id=tutorial.id,
                style=selected_style,
                volume=selected_volume,
                status="failed",
                error=str(exc),
            )

    async def mix_into_video(
            self,
            *,
            tutorial_id: str,
            video_path: Path,
            music_path: Path | None = None,
            volume: float | None = None,
    ) -> Path:
        track_path = music_path or self.storage.get_background_music_path(
            tutorial_id
        )
        if not track_path.exists():
            raise FileNotFoundError(
                f"Background music not found for tutorial {tutorial_id}. "
                "Generate it first with POST /tutorials/{id}/background-music"
            )

        selected_volume = (
            volume
            if volume is not None
            else settings.background_music_volume
        )

        return await asyncio.to_thread(
            self.mixer.mix,
            video_path=video_path,
            music_path=track_path,
            output_path=video_path,
            music_volume=selected_volume,
            codec=settings.video_codec,
            audio_codec=settings.video_audio_codec,
            bitrate=settings.video_bitrate,
        )

    def _resolve_duration_seconds(self, tutorial: Tutorial) -> float:
        manifest_path = self.storage.get_audio_dir(tutorial.id) / "manifest.json"
        if manifest_path.exists():
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            durations = [
                float(scene.get("duration_seconds") or 0.0)
                for scene in data.get("scenes", [])
            ]
            total = sum(durations)
            if total > 0:
                return total

        total = 0.0
        for index in range(1, len(tutorial.scenes) + 1):
            audio_path = self.storage.get_scene_audio_path(
                tutorial.id,
                index,
            )
            duration = self._wav_duration(audio_path)
            if duration:
                total += duration

        if total > 0:
            return total

        planned = sum(scene.duration for scene in tutorial.scenes)
        if planned > 0:
            return float(planned)

        return max(float(tutorial.duration_minutes) * 60.0, 30.0)

    def _wav_duration(self, path: Path) -> float | None:
        if not path.exists():
            return None

        try:
            with wave.open(str(path), "rb") as wav_file:
                frames = wav_file.getnframes()
                rate = wav_file.getframerate()
            if rate == 0:
                return None
            return round(frames / float(rate), 3)
        except Exception:
            return None

    def _seed_from_tutorial_id(self, tutorial_id: str) -> int:
        return sum(ord(char) for char in tutorial_id) % 1_000_000
