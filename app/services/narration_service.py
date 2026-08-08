import asyncio
from pathlib import Path

from loguru import logger

from app.config.settings import settings
from app.models.audio import (
    AudioGenerationStatus,
    SceneAudioResult,
    TutorialAudioResult,
)
from app.models.tutorial import Scene, Tutorial
from app.services.storage_service import StorageService
from app.tts.base import TTSEngine
from app.tts.factory import get_tts_engine


class NarrationService:
    """Generates per-scene narration audio for a video."""

    def __init__(
            self,
            storage: StorageService | None = None,
            tts_engine: TTSEngine | None = None,
            max_retries: int | None = None,
            retry_delay_seconds: float | None = None,
    ):
        self.storage = storage or StorageService()
        self.tts_engine = tts_engine or get_tts_engine()
        self.max_retries = (
            max_retries
            if max_retries is not None
            else settings.tts_max_retries
        )
        self.retry_delay_seconds = (
            retry_delay_seconds
            if retry_delay_seconds is not None
            else settings.tts_retry_delay_seconds
        )

    async def generate_for_tutorial(
            self,
            tutorial: Tutorial,
            force: bool = False,
    ) -> TutorialAudioResult:

        logger.info(
            f"Generating audio for video {tutorial.id} "
            f"({len(tutorial.scenes)} scenes)"
        )

        results: list[SceneAudioResult] = []

        for index, scene in enumerate(tutorial.scenes, start=1):
            result = await self._generate_scene_audio(
                tutorial_id=tutorial.id,
                scene_number=index,
                scene=scene,
                force=force,
            )
            results.append(result)

        generated = sum(
            1 for item in results
            if item.status == AudioGenerationStatus.SUCCESS
        )
        failed = len(results) - generated

        output = TutorialAudioResult(
            tutorial_id=tutorial.id,
            scenes=results,
            generated=generated,
            failed=failed,
        )

        self.storage.save_audio_manifest(output)

        logger.info(
            f"Audio generation finished for {tutorial.id}: "
            f"{generated} succeeded, {failed} failed"
        )

        return output

    async def _generate_scene_audio(
            self,
            tutorial_id: str,
            scene_number: int,
            scene: Scene,
            force: bool,
    ) -> SceneAudioResult:

        output_path = self.storage.get_scene_audio_path(
            tutorial_id=tutorial_id,
            scene_number=scene_number,
        )

        if output_path.exists() and not force:
            duration = self._wav_duration(output_path)
            logger.info(
                f"Reusing existing audio for scene {scene_number}: "
                f"{output_path}"
            )
            return SceneAudioResult(
                scene_number=scene_number,
                scene_title=scene.title,
                audio_path=str(output_path),
                duration_seconds=duration,
                status=AudioGenerationStatus.SUCCESS,
            )

        narration = (scene.narration or "").strip()

        if not narration:
            error = "Scene narration is empty"
            logger.error(
                f"Scene {scene_number} ({scene.title}): {error}"
            )
            return SceneAudioResult(
                scene_number=scene_number,
                scene_title=scene.title,
                status=AudioGenerationStatus.FAILED,
                error=error,
            )

        last_error: str | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(
                    f"Synthesizing scene {scene_number} "
                    f"({scene.title}) attempt {attempt}/{self.max_retries}"
                )

                duration = await asyncio.to_thread(
                    self.tts_engine.synthesize,
                    narration,
                    output_path,
                )

                return SceneAudioResult(
                    scene_number=scene_number,
                    scene_title=scene.title,
                    audio_path=str(output_path),
                    duration_seconds=duration,
                    status=AudioGenerationStatus.SUCCESS,
                )

            except Exception as exc:
                last_error = str(exc)
                logger.warning(
                    f"Scene {scene_number} attempt {attempt} failed: {exc}"
                )

                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay_seconds)

        logger.error(
            f"Scene {scene_number} ({scene.title}) failed after "
            f"{self.max_retries} attempts: {last_error}"
        )

        if output_path.exists():
            output_path.unlink(missing_ok=True)

        return SceneAudioResult(
            scene_number=scene_number,
            scene_title=scene.title,
            status=AudioGenerationStatus.FAILED,
            error=last_error,
        )

    def _wav_duration(
            self,
            path: Path
    ) -> float | None:

        try:
            import wave

            with wave.open(str(path), "rb") as wav_file:
                frames = wav_file.getnframes()
                rate = wav_file.getframerate()

            if rate == 0:
                return 0.0

            return round(frames / float(rate), 3)
        except Exception as exc:
            logger.warning(
                f"Could not read duration for {path}: {exc}"
            )
            return None
