"""Mix generated background music under narration in a final video."""

from pathlib import Path

from loguru import logger
from moviepy import (
    AudioFileClip,
    CompositeAudioClip,
    VideoFileClip,
    concatenate_audioclips,
)


class BackgroundMusicMixer:
    """Loops a background bed and mixes it under the narration track."""

    def mix(
            self,
            *,
            video_path: Path,
            music_path: Path,
            output_path: Path,
            music_volume: float = 0.12,
            codec: str = "libx264",
            audio_codec: str = "aac",
            bitrate: str = "2500k",
    ) -> Path:
        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")
        if not music_path.exists():
            raise FileNotFoundError(f"Background music not found: {music_path}")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        temp_output = output_path.with_name(
            f"{output_path.stem}.with-music{output_path.suffix}"
        )

        video_clip = VideoFileClip(str(video_path))
        narration_clip = video_clip.audio
        music_clip = AudioFileClip(str(music_path)).with_volume_scaled(
            max(0.0, min(music_volume, 1.0))
        )

        try:
            if music_clip.duration < video_clip.duration:
                loop_count = int(video_clip.duration / music_clip.duration) + 1
                music_clip = concatenate_audioclips(
                    [music_clip] * loop_count
                ).subclipped(0, video_clip.duration)
            else:
                music_clip = music_clip.subclipped(0, video_clip.duration)

            if narration_clip is not None:
                mixed_audio = CompositeAudioClip([music_clip, narration_clip])
            else:
                mixed_audio = music_clip

            final_clip = video_clip.with_audio(mixed_audio)
            final_clip.write_videofile(
                str(temp_output),
                codec=codec,
                audio_codec=audio_codec,
                bitrate=bitrate,
                logger=None,
                ffmpeg_params=["-pix_fmt", "yuv420p"],
            )
            final_clip.close()
        finally:
            video_clip.close()
            music_clip.close()
            if narration_clip is not None:
                narration_clip.close()

        if output_path.exists():
            output_path.unlink()
        temp_output.replace(output_path)

        logger.info(
            f"Mixed background music into {output_path} "
            f"(volume={music_volume})"
        )
        return output_path
