from __future__ import annotations

from pathlib import Path

import numpy as np
from loguru import logger
from moviepy import (
    AudioFileClip,
    CompositeVideoClip,
    ImageClip,
    VideoClip,
    concatenate_videoclips,
    vfx,
)
from PIL import Image, ImageDraw, ImageFont

from app.models.video import MotionStyle, VideoEffectsConfig
from app.services.audio_beats import (
    detect_beat_times,
    pick_cut_times,
    segment_durations_from_cuts,
)
from app.services.emoji_reactions import build_emoji_reaction_clips


class SceneRenderer:
    """Renders a single scene video from image(s) + audio with motion effects."""

    def __init__(
            self,
            fps: int,
            codec: str,
            audio_codec: str,
            bitrate: str,
            effects: VideoEffectsConfig,
            width: int = 1920,
            height: int = 1080,
    ):
        self.fps = fps
        self.codec = codec
        self.audio_codec = audio_codec
        self.bitrate = bitrate
        self.effects = effects
        self.width = width
        self.height = height

    def render_scene(
            self,
            *,
            image_path: Path | None = None,
            image_paths: list[Path] | None = None,
            audio_path: Path,
            output_path: Path,
            scene_title: str | None = None,
            scene_number: int = 1,
    ) -> float:

        output_path.parent.mkdir(parents=True, exist_ok=True)

        paths = self._resolve_image_paths(image_path, image_paths)
        if not paths:
            raise ValueError("No image paths provided for scene render")

        audio_clip = AudioFileClip(str(audio_path))
        duration = float(audio_clip.duration or 0.0)

        if duration <= 0:
            audio_clip.close()
            raise ValueError(
                f"Audio duration is invalid for {audio_path}"
            )

        beats = self._detect_beats(audio_path, duration)

        if len(paths) == 1:
            video_clip = self._build_motion_clip(
                image_path=paths[0],
                duration=duration,
                motion=self._motion_for_index(scene_number - 1),
            )
        else:
            video_clip = self._build_slideshow_clip(
                image_paths=paths,
                duration=duration,
                scene_number=scene_number,
                beat_times=beats,
            )

        layers = [video_clip]

        if (
            self.effects.title_overlay_enabled
            and scene_title
            and self.effects.title_overlay_seconds > 0
        ):
            layers.append(
                self._build_title_overlay(
                    title=scene_title,
                    duration=min(
                        self.effects.title_overlay_seconds,
                        max(duration * 0.45, 1.0),
                    ),
                )
            )

        if self.effects.emoji_reactions_enabled:
            layers.extend(
                build_emoji_reaction_clips(
                    beat_times=beats,
                    duration=duration,
                    width=self.width,
                    height=self.height,
                    emojis=self.effects.emoji_palette,
                    max_reactions=self.effects.emoji_max_per_scene,
                    reaction_duration=self.effects.emoji_reaction_seconds,
                    font_size=self.effects.emoji_font_size,
                    seed=scene_number * 17,
                )
            )

        if len(layers) > 1:
            video_clip = CompositeVideoClip(
                layers,
                size=(self.width, self.height),
            ).with_duration(duration)

        video_clip = video_clip.with_audio(audio_clip)

        fade_in = min(self.effects.fade_in_seconds, duration / 2)
        fade_out = min(self.effects.fade_out_seconds, duration / 2)
        fade_effects = []

        if fade_in > 0:
            fade_effects.append(vfx.FadeIn(fade_in))
        if fade_out > 0:
            fade_effects.append(vfx.FadeOut(fade_out))
        if fade_effects:
            video_clip = video_clip.with_effects(fade_effects)

        video_clip.write_videofile(
            str(output_path),
            fps=self.fps,
            codec=self.codec,
            audio_codec=self.audio_codec,
            bitrate=self.bitrate,
            logger=None,
            ffmpeg_params=["-pix_fmt", "yuv420p"],
        )

        video_clip.close()
        audio_clip.close()

        return round(duration, 3)

    def _detect_beats(
            self,
            audio_path: Path,
            duration: float,
    ) -> list[float]:
        if not (
            self.effects.beat_sync_enabled
            or self.effects.emoji_reactions_enabled
        ):
            return []

        try:
            beats = detect_beat_times(
                audio_path,
                max_beats=self.effects.beat_max_count,
                min_interval_seconds=self.effects.beat_min_interval_seconds,
            )
            logger.debug(
                f"Detected {len(beats)} beats in {audio_path.name} "
                f"(duration={duration:.2f}s)"
            )
            return beats
        except Exception as exc:
            logger.warning(f"Beat detection failed for {audio_path}: {exc}")
            return []

    def _resolve_image_paths(
            self,
            image_path: Path | None,
            image_paths: list[Path] | None,
    ) -> list[Path]:
        if image_paths:
            return [path for path in image_paths if path.exists()]
        if image_path is not None and image_path.exists():
            return [image_path]
        return []

    def _motion_for_index(self, index: int) -> MotionStyle:
        cycle = self.effects.motion_cycle or [MotionStyle.ZOOM_IN]
        return cycle[index % len(cycle)]

    def _build_slideshow_clip(
            self,
            *,
            image_paths: list[Path],
            duration: float,
            scene_number: int,
            beat_times: list[float] | None = None,
    ):
        count = len(image_paths)
        crossfade = min(
            self.effects.slideshow_crossfade_seconds,
            max(duration / (count * 3), 0.0),
        )

        if (
            self.effects.beat_sync_enabled
            and beat_times
            and count > 1
        ):
            cuts = pick_cut_times(
                beat_times,
                duration=duration,
                cut_count=count - 1,
            )
            segment_lengths = segment_durations_from_cuts(duration, cuts)
        else:
            segment_lengths = [duration / count] * count

        if crossfade <= 0 or count == 1:
            clips = [
                self._build_motion_clip(
                    image_path=path,
                    duration=segment_lengths[index],
                    motion=self._motion_for_index(
                        (scene_number - 1) * count + index
                    ),
                )
                for index, path in enumerate(image_paths)
            ]
            return concatenate_videoclips(clips, method="compose")

        total_overlap = crossfade * (count - 1)
        stretch = (duration + total_overlap) / max(sum(segment_lengths), 0.001)
        stretched = [length * stretch for length in segment_lengths]

        clips = []
        cursor = 0.0
        for index, path in enumerate(image_paths):
            clip = self._build_motion_clip(
                image_path=path,
                duration=stretched[index],
                motion=self._motion_for_index(
                    (scene_number - 1) * count + index
                ),
            )
            effects = []
            if index > 0:
                effects.append(vfx.CrossFadeIn(crossfade))
            if index < count - 1:
                effects.append(vfx.CrossFadeOut(crossfade))
            if effects:
                clip = clip.with_effects(effects)
            clips.append(clip.with_start(cursor))
            cursor += stretched[index] - crossfade

        return CompositeVideoClip(
            clips,
            size=(self.width, self.height),
        ).with_duration(duration)

    def _build_motion_clip(
            self,
            *,
            image_path: Path,
            duration: float,
            motion: MotionStyle,
    ):
        use_motion = (
            self.effects.motion_enabled
            and self.effects.zoom_enabled
            and self.effects.zoom_scale > 1.0
        )
        if not use_motion:
            return (
                ImageClip(str(image_path))
                .with_duration(duration)
                .resized(new_size=(self.width, self.height))
            )

        return self._build_ken_burns_clip(
            image_path=image_path,
            duration=duration,
            motion=motion,
        )

    def _build_ken_burns_clip(
            self,
            *,
            image_path: Path,
            duration: float,
            motion: MotionStyle,
    ) -> VideoClip:

        end_scale = max(self.effects.zoom_scale, 1.0)
        source = (
            Image.open(image_path)
            .convert("RGB")
            .resize(
                (
                    int(self.width * end_scale),
                    int(self.height * end_scale),
                ),
                Image.Resampling.LANCZOS,
            )
        )
        frame_array = np.array(source)
        source_height, source_width = frame_array.shape[:2]

        def make_frame(time: float) -> np.ndarray:
            progress = min(max(time / duration, 0.0), 1.0) if duration else 0.0
            scale, left_ratio, top_ratio = self._motion_crop(
                motion=motion,
                progress=progress,
                end_scale=end_scale,
            )
            crop_width = max(1, int(source_width / scale))
            crop_height = max(1, int(source_height / scale))
            max_left = max(0, source_width - crop_width)
            max_top = max(0, source_height - crop_height)
            left = int(max_left * left_ratio)
            top = int(max_top * top_ratio)
            cropped = frame_array[
                top: top + crop_height,
                left: left + crop_width,
            ]
            return np.array(
                Image.fromarray(cropped).resize(
                    (self.width, self.height),
                    Image.Resampling.LANCZOS,
                )
            )

        return VideoClip(make_frame, duration=duration).with_fps(self.fps)

    def _motion_crop(
            self,
            *,
            motion: MotionStyle,
            progress: float,
            end_scale: float,
    ) -> tuple[float, float, float]:
        """Return (scale, left_ratio, top_ratio) for the current frame."""

        if motion == MotionStyle.ZOOM_OUT:
            scale = end_scale - (end_scale - 1.0) * progress
            return scale, 0.5, 0.5

        if motion == MotionStyle.PAN_LEFT:
            return end_scale, 1.0 - progress, 0.5

        if motion == MotionStyle.PAN_RIGHT:
            return end_scale, progress, 0.5

        if motion == MotionStyle.PAN_UP:
            return end_scale, 0.5, 1.0 - progress

        if motion == MotionStyle.PAN_DOWN:
            return end_scale, 0.5, progress

        scale = 1.0 + (end_scale - 1.0) * progress
        return scale, 0.5, 0.5

    def _build_title_overlay(
            self,
            *,
            title: str,
            duration: float,
    ) -> ImageClip:
        bar_height = max(110, int(self.height * 0.12))
        canvas = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        top = self.height - bar_height - 48
        draw.rounded_rectangle(
            (48, top, self.width - 48, top + bar_height),
            radius=18,
            fill=(12, 16, 28, 190),
        )
        draw.rectangle(
            (48, top, 64, top + bar_height),
            fill=(56, 189, 248, 255),
        )

        font = self._load_font(self.effects.title_font_size)
        text = self._truncate_text(title, max_chars=48)
        text_bbox = draw.textbbox((0, 0), text, font=font)
        text_height = text_bbox[3] - text_bbox[1]
        text_y = top + (bar_height - text_height) // 2
        draw.text(
            (88, text_y),
            text,
            font=font,
            fill=(248, 250, 252, 255),
        )

        rgb = Image.new("RGB", canvas.size, (0, 0, 0))
        rgb.paste(canvas, mask=canvas.split()[-1])
        alpha = np.array(canvas.split()[-1]).astype("float32") / 255.0

        overlay = ImageClip(np.array(rgb)).with_duration(duration)
        mask = ImageClip(alpha, is_mask=True).with_duration(duration)
        overlay = overlay.with_mask(mask)
        overlay = overlay.with_effects(
            [
                vfx.FadeIn(min(0.35, duration / 3)),
                vfx.FadeOut(min(0.45, duration / 3)),
            ]
        )
        return overlay

    def _load_font(self, size: int) -> ImageFont.ImageFont:
        candidates = [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        ]
        for path in candidates:
            if Path(path).exists():
                try:
                    return ImageFont.truetype(path, size=size)
                except OSError:
                    continue
        return ImageFont.load_default()

    def _truncate_text(self, text: str, max_chars: int) -> str:
        text = " ".join((text or "").split())
        if len(text) <= max_chars:
            return text
        return text[: max_chars - 1].rstrip() + "…"
