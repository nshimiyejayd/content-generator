from pydantic import AliasChoices, BaseModel, Field


class TutorialPlan(BaseModel):

    title: str

    overview: str

    content_goals: list[str] = Field(
        validation_alias=AliasChoices(
            "content_goals",
            "learning_objectives",
        ),
        description="What the viewer should take away from the video",
    )

    scene_titles: list[str]


class SceneOutline(BaseModel):

    title: str

    duration: int

    key_points: list[str]
