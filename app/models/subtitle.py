from enum import Enum

from pydantic import BaseModel, Field


class SubtitleGenerationStatus(str, Enum):

    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class SubtitleGenerateRequest(BaseModel):

    force: bool = Field(
        default=False,
        description="Regenerate subtitle files even if they exist",
    )

    burn_in: bool | None = Field(
        default=None,
        description="Burn subtitles into the final MP4 (overrides env default)",
    )


class SubtitleCue(BaseModel):

    index: int
    start_seconds: float
    end_seconds: float
    text: str


class SceneSubtitleResult(BaseModel):

    scene_number: int
    scene_title: str
    srt_path: str | None = None
    cue_count: int = 0
    duration_seconds: float | None = None
    status: SubtitleGenerationStatus
    error: str | None = None


class TutorialSubtitleResult(BaseModel):

    tutorial_id: str
    language: str
    scenes: list[SceneSubtitleResult]
    final_srt_path: str | None = None
    final_vtt_path: str | None = None
    burned_video_path: str | None = None
    cue_count: int = 0
    generated: int = 0
    failed: int = 0
