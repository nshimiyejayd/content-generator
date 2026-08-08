from enum import Enum

from pydantic import BaseModel, Field


class BackgroundMusicStyle(str, Enum):

    CALM = "calm"
    UPBEAT = "upbeat"
    CORPORATE = "corporate"
    CINEMATIC = "cinematic"


class BackgroundMusicGenerateRequest(BaseModel):

    force: bool = Field(
        default=False,
        description="Regenerate background music even if it already exists",
    )

    style: BackgroundMusicStyle | None = Field(
        default=None,
        description="Ambient style (defaults to BACKGROUND_MUSIC_STYLE)",
    )

    volume: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Playback volume when mixed into the final video",
    )


class BackgroundMusicResult(BaseModel):

    tutorial_id: str

    audio_path: str | None = None

    duration_seconds: float | None = None

    style: BackgroundMusicStyle

    volume: float

    status: str

    error: str | None = None
