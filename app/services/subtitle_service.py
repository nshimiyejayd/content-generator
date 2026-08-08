from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

from loguru import logger

from app.config.settings import settings
from app.models.subtitle import (
    SceneSubtitleResult,
    SubtitleGenerationStatus,
    TutorialSubtitleResult,
)
from app.models.tutorial import Tutorial
from app.services.storage_service import StorageService
from app.services.subtitle_builder import (
    Cue,
    render_srt,
    render_vtt,
    shift_cues,
    split_narration_into_cues,
)


class SubtitleService:
    """Builds SRT/VTT captions from scene narration and actual audio timing."""

    def __init__(
            self,
            storage: StorageService | None = None,
            language: str | None = None,
            max_chars_per_line: int | None = None,
            burn_in: bool | None = None,
    ):
        self.storage = storage or StorageService()
        self.language = language or settings.subtitle_language
        self.max_chars_per_line = (
            max_chars_per_line
            if max_chars_per_line is not None
            else settings.subtitle_max_chars_per_line
        )
        self.burn_in_default = (
            burn_in
            if burn_in is not None
            else settings.subtitle_burn_in
        )

    def generate_for_tutorial(
            self,
            tutorial: Tutorial,
            *,
            force: bool = False,
            burn_in: bool | None = None,
            scene_durations: dict[int, float] | None = None,
    ) -> TutorialSubtitleResult:

        should_burn = (
            self.burn_in_default if burn_in is None else burn_in
        )

        final_srt = self.storage.get_final_subtitle_path(
            tutorial.id,
            self.language,
            extension="srt",
        )
        final_vtt = self.storage.get_final_subtitle_path(
            tutorial.id,
            self.language,
            extension="vtt",
        )

        if (
            not force
            and final_srt.exists()
            and final_vtt.exists()
            and not should_burn
        ):
            logger.info(
                f"Reusing existing subtitles for {tutorial.id}: {final_srt}"
            )
            return TutorialSubtitleResult(
                tutorial_id=tutorial.id,
                language=self.language,
                scenes=[],
                final_srt_path=str(final_srt),
                final_vtt_path=str(final_vtt),
                burned_video_path=None,
                cue_count=self._count_srt_cues(final_srt),
                generated=0,
                failed=0,
            )

        scene_results: list[SceneSubtitleResult] = []
        all_cues: list[Cue] = []
        offset = 0.0
        generated = 0
        failed = 0

        for index, scene in enumerate(tutorial.scenes, start=1):
            duration = self._resolve_scene_duration(
                tutorial_id=tutorial.id,
                scene_number=index,
                scene_durations=scene_durations,
                planned_duration=float(scene.duration),
            )

            if duration is None or duration <= 0:
                failed += 1
                scene_results.append(
                    SceneSubtitleResult(
                        scene_number=index,
                        scene_title=scene.title,
                        status=SubtitleGenerationStatus.FAILED,
                        error="Missing duration for scene (need audio/video)",
                    )
                )
                continue

            local_cues = split_narration_into_cues(
                scene.narration,
                start_offset=0.0,
                duration_seconds=duration,
                max_chars_per_line=self.max_chars_per_line,
            )

            scene_srt = self.storage.get_scene_subtitle_path(
                tutorial.id,
                index,
            )
            scene_srt.write_text(render_srt(local_cues), encoding="utf-8")

            absolute_cues = shift_cues(local_cues, offset)
            all_cues.extend(absolute_cues)
            offset += duration
            generated += 1

            scene_results.append(
                SceneSubtitleResult(
                    scene_number=index,
                    scene_title=scene.title,
                    srt_path=str(scene_srt),
                    cue_count=len(local_cues),
                    duration_seconds=round(duration, 3),
                    status=SubtitleGenerationStatus.SUCCESS,
                )
            )

        final_srt.parent.mkdir(parents=True, exist_ok=True)
        final_srt.write_text(render_srt(all_cues), encoding="utf-8")
        final_vtt.write_text(render_vtt(all_cues), encoding="utf-8")

        burned_path: str | None = None
        if should_burn and generated > 0:
            video_path = self.storage.get_final_video_path(tutorial.id)
            if video_path.exists():
                try:
                    burned = self._burn_subtitles(video_path, final_srt)
                    burned_path = str(burned)
                except Exception as exc:
                    logger.warning(
                        f"Subtitle burn-in failed for {tutorial.id}: {exc}"
                    )
            else:
                logger.warning(
                    f"Cannot burn subtitles; final video missing: {video_path}"
                )

        result = TutorialSubtitleResult(
            tutorial_id=tutorial.id,
            language=self.language,
            scenes=scene_results,
            final_srt_path=str(final_srt),
            final_vtt_path=str(final_vtt),
            burned_video_path=burned_path,
            cue_count=len(all_cues),
            generated=generated,
            failed=failed,
        )
        self.storage.save_subtitle_manifest(result)

        logger.info(
            f"Subtitles generated for {tutorial.id}: "
            f"{result.cue_count} cues, {generated} scenes, "
            f"burn_in={bool(burned_path)}"
        )
        return result

    def _resolve_scene_duration(
            self,
            *,
            tutorial_id: str,
            scene_number: int,
            scene_durations: dict[int, float] | None,
            planned_duration: float,
    ) -> float | None:

        if scene_durations and scene_number in scene_durations:
            value = scene_durations[scene_number]
            if value and value > 0:
                return float(value)

        video_manifest = (
            self.storage.get_final_video_dir(tutorial_id) / "manifest.json"
        )
        duration = self._duration_from_manifest(
            video_manifest,
            scene_number,
        )
        if duration:
            return duration

        audio_manifest = (
            self.storage.get_audio_dir(tutorial_id) / "manifest.json"
        )
        duration = self._duration_from_manifest(
            audio_manifest,
            scene_number,
        )
        if duration:
            return duration

        audio_path = self.storage.get_scene_audio_path(
            tutorial_id,
            scene_number,
        )
        if audio_path.exists():
            wav_duration = self._wav_duration(audio_path)
            if wav_duration:
                return wav_duration

        if planned_duration > 0:
            logger.warning(
                f"Using planned scene duration for subtitles "
                f"(scene {scene_number}): {planned_duration}s"
            )
            return planned_duration

        return None

    def _duration_from_manifest(
            self,
            manifest_path: Path,
            scene_number: int,
    ) -> float | None:

        if not manifest_path.exists():
            return None

        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception:
            return None

        for scene in data.get("scenes", []):
            if scene.get("scene_number") != scene_number:
                continue
            value = scene.get("duration_seconds")
            if value is not None and float(value) > 0:
                return float(value)
        return None

    def _wav_duration(self, path: Path) -> float | None:
        try:
            with wave.open(str(path), "rb") as wav_file:
                frames = wav_file.getnframes()
                rate = wav_file.getframerate()
                if rate <= 0:
                    return None
                return round(frames / float(rate), 3)
        except Exception as exc:
            logger.warning(f"Could not read WAV duration for {path}: {exc}")
            return None

    def _burn_subtitles(self, video_path: Path, srt_path: Path) -> Path:
        from app.services.ffmpeg_utils import get_ffmpeg_executable

        output_path = self.storage.get_burned_video_path(video_path.parent)
        temp_path = output_path.with_suffix(".tmp.mp4")
        ffmpeg = get_ffmpeg_executable()

        # Use a short relative path for the subtitles filter — Windows drive
        # letters and backslashes are fragile inside ffmpeg filtergraphs.
        work_dir = srt_path.parent
        local_srt = work_dir / "burn.srt"
        local_srt.write_text(srt_path.read_text(encoding="utf-8"), encoding="utf-8")

        style = (
            "FontName=Arial,FontSize=22,PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,"
            "MarginV=48,Alignment=2"
        )
        vf = f"subtitles=burn.srt:force_style='{style}'"

        command = [
            ffmpeg,
            "-y",
            "-i",
            str(video_path.resolve()),
            "-vf",
            vf,
            "-c:a",
            "copy",
            "-c:v",
            settings.video_codec,
            "-b:v",
            settings.video_bitrate,
            "-pix_fmt",
            "yuv420p",
            str(temp_path.resolve()),
        ]

        logger.info(f"Burning subtitles into {output_path} via {ffmpeg}")
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            cwd=str(work_dir.resolve()),
        )
        if completed.returncode != 0:
            raise RuntimeError(
                completed.stderr.strip() or "ffmpeg subtitle burn-in failed"
            )

        temp_path.replace(output_path)
        return output_path

    def _count_srt_cues(self, path: Path) -> int:
        text = path.read_text(encoding="utf-8")
        return sum(
            1 for line in text.splitlines()
            if "-->" in line
        )
