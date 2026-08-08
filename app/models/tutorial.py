from pydantic import BaseModel, Field

from app.models.image import ImageSceneStatus


class TutorialRequest(BaseModel):

    topic: str = Field(
        description="Video topic or idea for the YouTube content"
    )

    level: str = Field(
        default="general",
        description=(
            "Audience tone/depth "
            "(e.g. general, beginner, enthusiast, advanced)"
        ),
    )

    duration_minutes: int = 10


class Scene(BaseModel):

    title: str

    duration: int = Field(
        description="Scene duration in seconds"
    )

    narration: str

    visual_prompt: str

    optimized_prompt: str | None = None

    image_path: str | None = None

    image_paths: list[str] = Field(default_factory=list)

    image_status: ImageSceneStatus | None = None


class Tutorial(BaseModel):

    id: str

    title: str

    topic: str

    level: str

    duration_minutes: int

    scenes: list[Scene]

    created_at: str
