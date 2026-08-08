from enum import Enum

from pydantic import BaseModel, Field


class ImageGenerationStatus(str, Enum):

    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


class ImageSceneStatus(str, Enum):

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class VisualStyle(str, Enum):

    FLAT_ILLUSTRATION = "flat_illustration"
    INFOGRAPHIC = "infographic"
    WHITEBOARD = "whiteboard"
    CODE_FOCUS = "code_focus"


class ImageGenerateRequest(BaseModel):

    force: bool = Field(
        default=False,
        description="Regenerate images even if files already exist"
    )

    style: VisualStyle | None = Field(
        default=None,
        description="Optional visual style override for this run"
    )

    images_per_scene: int | None = Field(
        default=None,
        ge=1,
        le=10,
        description="How many Pexels images to fetch per scene",
    )


class VisualBrief(BaseModel):
    """Structured brief produced by the prompt optimizer."""

    layout: str = Field(
        description="intro | concept | code | split | grid | conclusion"
    )
    headline: str
    subheadline: str | None = None
    bullets: list[str] = Field(default_factory=list)
    code_blocks: list[dict[str, str]] = Field(default_factory=list)
    badges: list[str] = Field(default_factory=list)
    callout: str | None = None
    emphasis: str | None = None
    style: str = VisualStyle.FLAT_ILLUSTRATION.value
    optimized_prompt: str = ""


class SceneImageResult(BaseModel):

    scene_number: int

    scene_title: str

    image_path: str | None = None

    image_paths: list[str] = Field(default_factory=list)

    search_queries: list[str] = Field(default_factory=list)

    optimized_prompt: str | None = None

    layout: str | None = None

    engine: str | None = None

    status: ImageGenerationStatus

    error: str | None = None


class TutorialImageResult(BaseModel):

    tutorial_id: str

    style: str

    scenes: list[SceneImageResult]

    generated: int

    failed: int
