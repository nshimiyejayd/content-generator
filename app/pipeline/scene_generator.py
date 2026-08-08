from loguru import logger

from app.config.settings import settings
from app.models.pipeline import SceneOutline, TutorialPlan
from app.models.tutorial import TutorialRequest
from app.services.ollama_service import OllamaService


class SceneGenerator:

    def __init__(
            self,
            ollama: OllamaService
    ):
        self.ollama = ollama

    async def generate(
            self,
            request: TutorialRequest,
            plan: TutorialPlan
    ) -> list[SceneOutline]:

        total_seconds = request.duration_minutes * 60
        scene_titles = "\n".join(
            f"- {title}" for title in plan.scene_titles
        )

        prompt = f"""
You are a YouTube scene designer for the channel {settings.channel_name}.

Expand the video content plan into timed scenes.
Respond with JSON only. No markdown.

Title: {plan.title}
Overview: {plan.overview}
Audience: {request.level}
Total duration seconds: {total_seconds}
Host: {settings.creator_name}
Channel: {settings.channel_name}

Scene titles:
{scene_titles}

Content goals:
{plan.content_goals}

Return this exact JSON shape:
{{
  "scenes": [
    {{
      "title": "scene title",
      "duration": 60,
      "key_points": ["point 1", "point 2"]
    }}
  ]
}}

Rules:
- Use every scene title from the plan in the same order
- Duration values are seconds and must sum close to {total_seconds}
- Each scene should have 2 to 4 key points
- Keep pacing appropriate for a {request.level} audience
- For "Introduction" key points must include:
  1. Welcome viewers to {settings.channel_name}
  2. Host introduces as {settings.creator_name}
  3. Briefly hook and preview what this video covers
- For "Conclusion" key points must include:
  1. Recap the main takeaways
  2. Thank the audience
  3. Invite them to like, subscribe, and watch more on {settings.channel_name}
- Middle scenes should deliver the content clearly for a creator audience
  (explain, review, list, tell, or argue — whatever fits the topic)
"""

        logger.info(
            f"Generating scenes for: {plan.title}"
        )

        data = await self.ollama.generate_json(prompt)

        return [
            SceneOutline(**scene)
            for scene in data["scenes"]
        ]
