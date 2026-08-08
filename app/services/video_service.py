import asyncio
from pathlib import Path

from loguru import logger
from moviepy import VideoFileClip

from app.config.settings import settings
from app.models.video import (
    SceneVideoResult,
    TutorialVideoResult,
    VideoEffectsConfig,
    VideoGenerationStatus,
)
from app.models.tutorial import Tutorial
from app.models.background_music import BackgroundMusicStyle
from app.services.background_music_service import BackgroundMusicService
from app.services.scene_renderer import SceneRenderer
from app.services.storage_service import StorageService
from app.services.subtitle_service import SubtitleService
from app.services.video_merger import VideoMerger


class VideoService:
    """Generates local scene videos and the final merged MP4."""

    def __init__(
            self,
            storage: StorageService | None = None,
            scene_renderer: SceneRenderer | None = None,
            video_merger: VideoMerger | None = None,
            subtitle_service: SubtitleService | None = None,
            background_music_service: BackgroundMusicService | None = None,
            max_retries: int | None = None,
            retry_delay_seconds: float | None = None,
            parallel_workers: int | None = None,
    ):
        self.storage = storage or StorageService()
        effects = VideoEffectsConfig(
            fade_in_seconds=settings.video_fade_in_seconds,
            fade_out_seconds=settings.video_fade_out_seconds,
            zoom_enabled=settings.video_zoom_enabled,
            zoom_scale=settings.video_zoom_scale,
            motion_enabled=settings.video_motion_enabled,
            slideshow_crossfade_seconds=(
                settings.video_slideshow_crossfade_seconds
            ),
            scene_transition_seconds=(
                settings.video_scene_transition_seconds
            ),
            title_overlay_enabled=settings.video_title_overlay_enabled,
            title_overlay_seconds=settings.video_title_overlay_seconds,
            title_font_size=settings.video_title_font_size,
            beat_sync_enabled=settings.video_beat_sync_enabled,
            beat_max_count=settings.video_beat_max_count,
            beat_min_interval_seconds=(
                settings.video_beat_min_interval_seconds
            ),
            emoji_reactions_enabled=(
                settings.video_emoji_reactions_enabled
            ),
            emoji_max_per_scene=settings.video_emoji_max_per_scene,
            emoji_reaction_seconds=(
                settings.video_emoji_reaction_seconds
            ),
            emoji_font_size=settings.video_emoji_font_size,
            emoji_palette=[
                item.strip()
                for item in settings.video_emoji_palette.split(",")
                if item.strip()
            ],
        )
        self.scene_renderer = scene_renderer or SceneRenderer(
            fps=settings.video_fps,
            codec=settings.video_codec,
            audio_codec=settings.video_audio_codec,
            bitrate=settings.video_bitrate,
            effects=effects,
            width=settings.image_width,
            height=settings.image_height,
        )
        self.video_merger = video_merger or VideoMerger(
            codec=settings.video_codec,
            audio_codec=settings.video_audio_codec,
            bitrate=settings.video_bitrate,
            fps=settings.video_fps,
            transition_seconds=settings.video_scene_transition_seconds,
        )
        self.subtitle_service = subtitle_service or SubtitleService(
            storage=self.storage
        )
        self.background_music_service = (
            background_music_service or BackgroundMusicService(
                storage=self.storage
            )
        )
        self.max_retries = (
            max_retries
            if max_retries is not None
            else settings.video_max_retries
        )
        self.retry_delay_seconds = (
            retry_delay_seconds
            if retry_delay_seconds is not None
            else settings.video_retry_delay_seconds
        )
        workers = (
            parallel_workers
            if parallel_workers is not None
            else settings.video_parallel_workers
        )
        self.parallel_workers = max(1, int(workers))

    async def generate_for_tutorial(
            self,
            tutorial: Tutorial,
            force: bool = False,
            failed_only: bool = False,
            subtitles: bool | None = None,
            burn_in_subtitles: bool | None = None,
            background_music: bool | None = None,
            background_music_style: str | None = None,
            background_music_volume: float | None = None,
    ) -> TutorialVideoResult:

        create_subtitles = (
            settings.subtitle_enabled if subtitles is None else subtitles
        )
        use_background_music = (
            settings.background_music_enabled
            if background_music is None
            else background_music
        )
        music_style = (
            BackgroundMusicStyle(background_music_style)
            if background_music_style
            else BackgroundMusicStyle(settings.background_music_style)
        )
        music_volume = (
            background_music_volume
            if background_music_volume is not None
            else settings.background_music_volume
        )

        logger.info(
            f"Generating video for content {tutorial.id} "
            f"({len(tutorial.scenes)} scenes, force={force}, "
            f"failed_only={failed_only}, subtitles={create_subtitles}, "
            f"background_music={use_background_music}, "
            f"workers={self.parallel_workers})"
        )

        semaphore = asyncio.Semaphore(self.parallel_workers)

        async def _bounded_render(
                scene_number: int,
                scene_title: str,
        ) -> SceneVideoResult:
            async with semaphore:
                return await self._render_scene(
                    tutorial=tutorial,
                    scene_number=scene_number,
                    scene_title=scene_title,
                    force=force,
                    failed_only=failed_only,
                )

        results = await asyncio.gather(
            *[
                _bounded_render(index, scene.title)
                for index, scene in enumerate(tutorial.scenes, start=1)
            ]
        )
        results = list(results)

        generated = sum(
            1 for item in results
            if item.status == VideoGenerationStatus.SUCCESS
        )
        failed = len(results) - generated

        final_video_path: str | None = None
        subtitle_path: str | None = None
        subtitle_vtt_path: str | None = None
        background_music_path: str | None = None
        background_music_applied = False

        if generated > 0:
            successful_scene_paths = [
                Path(item.scene_video_path)
                for item in results
                if item.status == VideoGenerationStatus.SUCCESS
                and item.scene_video_path is not None
            ]

            if successful_scene_paths:
                merged_path = await asyncio.to_thread(
                    self.video_merger.merge,
                    scene_paths=successful_scene_paths,
                    output_path=self.storage.get_final_video_path(
                        tutorial.id
                    ),
                )
                final_video_path = str(merged_path)

                if use_background_music:
                    music_result = await self._ensure_background_music(
                        tutorial=tutorial,
                        force=force,
                        style=music_style,
                        volume=music_volume,
                    )
                    if music_result.audio_path:
                        background_music_path = music_result.audio_path
                        await self.background_music_service.mix_into_video(
                            tutorial_id=tutorial.id,
                            video_path=merged_path,
                            music_path=Path(music_result.audio_path),
                            volume=music_volume,
                        )
                        background_music_applied = True

                if create_subtitles:
                    scene_durations = {
                        item.scene_number: float(item.duration_seconds)
                        for item in results
                        if item.status == VideoGenerationStatus.SUCCESS
                        and item.duration_seconds
                    }
                    subtitle_result = await asyncio.to_thread(
                        self.subtitle_service.generate_for_tutorial,
                        tutorial,
                        force=True,
                        burn_in=burn_in_subtitles,
                        scene_durations=scene_durations,
                    )
                    subtitle_path = subtitle_result.final_srt_path
                    subtitle_vtt_path = subtitle_result.final_vtt_path
                    if subtitle_result.burned_video_path:
                        final_video_path = subtitle_result.burned_video_path

        output = TutorialVideoResult(
            tutorial_id=tutorial.id,
            scenes=results,
            final_video_path=final_video_path,
            subtitle_path=subtitle_path,
            subtitle_vtt_path=subtitle_vtt_path,
            background_music_path=background_music_path,
            background_music_applied=background_music_applied,
            generated=generated,
            failed=failed,
        )

        self.storage.save_video_manifest(output)

        logger.info(
            f"Video generation finished for {tutorial.id}: "
            f"{generated} succeeded, {failed} failed"
        )

        return output

    async def _ensure_background_music(
            self,
            *,
            tutorial: Tutorial,
            force: bool,
            style: BackgroundMusicStyle,
            volume: float,
    ):
        music_path = self.storage.get_background_music_path(tutorial.id)
        should_generate = (
            force
            or settings.background_music_auto_generate
            or not music_path.exists()
        )
        return await self.background_music_service.generate_for_tutorial(
            tutorial,
            force=should_generate,
            style=style,
            volume=volume,
        )

    async def _render_scene(
            self,
            *,
            tutorial: Tutorial,
            scene_number: int,
            scene_title: str,
            force: bool,
            failed_only: bool,
    ) -> SceneVideoResult:

        image_paths = self.storage.get_scene_image_paths(
            tutorial.id,
            scene_number,
        )
        audio_path = self.storage.get_scene_audio_path(
            tutorial.id,
            scene_number,
        )
        output_path = self.storage.get_scene_video_path(
            tutorial.id,
            scene_number,
        )

        if not image_paths:
            return SceneVideoResult(
                scene_number=scene_number,
                scene_title=scene_title,
                status=VideoGenerationStatus.FAILED,
                error=(
                    f"Missing image asset(s) for scene {scene_number}"
                ),
            )

        if not audio_path.exists():
            return SceneVideoResult(
                scene_number=scene_number,
                scene_title=scene_title,
                status=VideoGenerationStatus.FAILED,
                error=f"Missing audio asset: {audio_path}",
            )

        if failed_only and output_path.exists() and not force:
            logger.info(
                f"Skipping already rendered scene {scene_number}: {output_path}"
            )
            return SceneVideoResult(
                scene_number=scene_number,
                scene_title=scene_title,
                scene_video_path=str(output_path),
                duration_seconds=self._video_duration(output_path),
                status=VideoGenerationStatus.SUCCESS,
            )

        if output_path.exists() and not force:
            logger.info(
                f"Reusing existing scene video {scene_number}: {output_path}"
            )
            return SceneVideoResult(
                scene_number=scene_number,
                scene_title=scene_title,
                scene_video_path=str(output_path),
                duration_seconds=self._video_duration(output_path),
                status=VideoGenerationStatus.SUCCESS,
            )

        if force and output_path.exists():
            output_path.unlink(missing_ok=True)

        last_error: str | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(
                    f"Rendering scene video {scene_number} ({scene_title}) "
                    f"attempt {attempt}/{self.max_retries}"
                )
                duration = await asyncio.to_thread(
                    self.scene_renderer.render_scene,
                    image_paths=image_paths,
                    audio_path=audio_path,
                    output_path=output_path,
                    scene_title=scene_title,
                    scene_number=scene_number,
                )
                return SceneVideoResult(
                    scene_number=scene_number,
                    scene_title=scene_title,
                    scene_video_path=str(output_path),
                    duration_seconds=duration,
                    status=VideoGenerationStatus.SUCCESS,
                )
            except Exception as exc:
                last_error = str(exc)
                logger.warning(
                    f"Scene video {scene_number} attempt {attempt} failed: {exc}"
                )
                if output_path.exists():
                    output_path.unlink(missing_ok=True)
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay_seconds)

        return SceneVideoResult(
            scene_number=scene_number,
            scene_title=scene_title,
            status=VideoGenerationStatus.FAILED,
            error=last_error,
        )

    def _video_duration(
            self,
            path: Path
    ) -> float | None:

        try:
            clip = VideoFileClip(str(path))
            duration = round(float(clip.duration or 0.0), 3)
            clip.close()
            return duration
        except Exception as exc:
            logger.warning(
                f"Could not read duration for video {path}: {exc}"
            )
            return None
