from loguru import logger

from app.config.settings import settings
from app.models.pipeline import TutorialPlan
from app.models.tutorial import TutorialRequest
from app.services.ollama_service import OllamaService


INTRO_TITLE = "Introduction"
CONCLUSION_TITLE = "Conclusion"


class PlanningAgent:

    def __init__(
            self,
            ollama: OllamaService
    ):
        self.ollama = ollama

    async def plan(
            self,
            request: TutorialRequest
    ) -> TutorialPlan:

        prompt = f"""
You are a YouTube content planner for the channel {settings.channel_name}.

Create a clear video content plan for the topic below.
The topic may be a tutorial, review, explainer, listicle, story,
opinion piece, or any other creator format — choose the structure
that best fits the topic.
Respond with JSON only. No markdown.

Topic: {request.topic}
Audience: {request.level}
Total duration: {request.duration_minutes} minutes
Host: {settings.creator_name}
Channel: {settings.channel_name}

Return this exact JSON shape:
{{
  "title": "engaging YouTube video title",
  "overview": "1-2 sentence overview of the video",
  "content_goals": ["goal 1", "goal 2"],
  "scene_titles": ["Introduction", "main segment", "Conclusion"]
}}

Rules:
- Create 5 to 8 scene titles total
- The FIRST scene title MUST be exactly "Introduction"
- The LAST scene title MUST be exactly "Conclusion"
- Middle scenes should cover the topic in a natural viewer-friendly flow
- Keep titles short, punchy, and suitable for on-screen sections
- Match tone and depth to the audience ({request.level})
- Do not use "Summary" as a scene title; use "Conclusion"
- content_goals should describe what the viewer should take away
  (not limited to learning objectives)
"""

        logger.info(f"Planning video content for: {request.topic}")

        data = await self.ollama.generate_json(prompt)
        plan = TutorialPlan(**data)
        plan.scene_titles = self._ensure_intro_and_conclusion(
            plan.scene_titles
        )

        return plan

    def _ensure_intro_and_conclusion(
            self,
            scene_titles: list[str]
    ) -> list[str]:

        titles = [
            title for title in scene_titles
            if title.strip().lower() not in {
                "introduction",
                "intro",
                "conclusion",
                "summary",
                "outro"
            }
        ]

        return [INTRO_TITLE, *titles, CONCLUSION_TITLE]
