from pathlib import Path

from moviepy import VideoFileClip, concatenate_videoclips, vfx


class VideoMerger:
    """Merges rendered scene videos into a final YouTube video."""

    def __init__(
            self,
            codec: str,
            audio_codec: str,
            bitrate: str,
            fps: int,
            transition_seconds: float = 0.0,
    ):
        self.codec = codec
        self.audio_codec = audio_codec
        self.bitrate = bitrate
        self.fps = fps
        self.transition_seconds = max(0.0, transition_seconds)

    def merge(
            self,
            *,
            scene_paths: list[Path],
            output_path: Path,
    ) -> Path:

        if not scene_paths:
            raise ValueError("No scene videos were provided for merging")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        clips = [VideoFileClip(str(path)) for path in scene_paths]
        styled = [
            self._style_transition(clip, index, len(clips))
            for index, clip in enumerate(clips)
        ]
        final_clip = concatenate_videoclips(styled, method="chain")

        final_clip.write_videofile(
            str(output_path),
            fps=self.fps,
            codec=self.codec,
            audio_codec=self.audio_codec,
            bitrate=self.bitrate,
            logger=None,
            ffmpeg_params=["-pix_fmt", "yuv420p"],
        )

        final_clip.close()
        for clip in clips:
            clip.close()

        return output_path

    def _style_transition(self, clip, index: int, total: int):
        """Add edge fades / slide-ins without overlapping audio tracks."""

        duration = float(clip.duration or 0.0)
        if duration <= 0:
            return clip

        edge = min(
            self.transition_seconds,
            duration / 3 if duration else 0.0,
        )
        if edge <= 0:
            return clip

        effects = []
        if index > 0:
            effects.append(vfx.FadeIn(edge))
            side = "left" if index % 2 else "right"
            effects.append(vfx.SlideIn(edge, side=side))
        if index < total - 1:
            effects.append(vfx.FadeOut(edge))

        return clip.with_effects(effects) if effects else clip
