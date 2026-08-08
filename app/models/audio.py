from enum import Enum

from pydantic import BaseModel, Field


class AudioGenerationStatus(str, Enum):

    SUCCESS = "success"
    FAILED = "failed"


class AudioGenerateRequest(BaseModel):

    force: bool = Field(
        default=False,
        description="Regenerate audio even if files already exist"
    )


class SceneAudioResult(BaseModel):

    scene_number: int

    scene_title: str

    audio_path: str | None = None

    duration_seconds: float | None = None

    status: AudioGenerationStatus

    error: str | None = None


class TutorialAudioResult(BaseModel):

    tutorial_id: str

    scenes: list[SceneAudioResult]

    generated: int

    failed: int
