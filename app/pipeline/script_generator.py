from loguru import logger

from app.config.settings import settings
from app.models.pipeline import SceneOutline
from app.models.tutorial import Scene, TutorialRequest
from app.pipeline.planning_agent import CONCLUSION_TITLE, INTRO_TITLE
from app.services.ollama_service import OllamaService


class ScriptGenerator:

    def __init__(
            self,
            ollama: OllamaService
    ):
        self.ollama = ollama

    async def generate_scene(
            self,
            request: TutorialRequest,
            outline: SceneOutline,
            tutorial_title: str
    ) -> Scene:

        key_points = "\n".join(
            f"- {point}" for point in outline.key_points
        )
        scene_rules = self._scene_rules(
            scene_title=outline.title,
            topic=request.topic
        )

        prompt = f"""
You are an expert YouTube script writer for the channel {settings.channel_name}.

Write narration and a visual prompt for one video scene.
The video may be any creator format (explainer, review, listicle,
story, opinion, how-to, etc.) — match the tone to the topic.
Respond with JSON only. No markdown.

Video title: {tutorial_title}
Topic: {request.topic}
Audience: {request.level}
Host: {settings.creator_name}
Channel: {settings.channel_name}

Scene title: {outline.title}
Scene duration seconds: {outline.duration}
Key points:
{key_points}

Return this exact JSON shape:
{{
  "title": "{outline.title}",
  "duration": {outline.duration},
  "narration": "spoken script for the scene",
  "visual_prompt": "description of what should appear on screen"
}}

Rules:
- Narration should sound natural when spoken aloud
- Use short spoken sentences; avoid long comma-separated lists in one breath
- When listing three or more items, split them into separate sentences
- Fit the narration length to about {outline.duration} seconds
- Keep language suitable for a {request.level} audience
- Visual prompt should describe a clear, camera-ready on-screen visual
  that can be matched with real stock photos (people, places, objects,
  workplaces, nature) rather than abstract diagrams when possible
- Do not include markdown or stage directions in narration
{scene_rules}
"""

        logger.info(
            f"Generating script for scene: {outline.title}"
        )

        data = await self.ollama.generate_json(prompt)

        return Scene(
            title=data.get("title", outline.title),
            duration=data.get("duration", outline.duration),
            narration=data["narration"],
            visual_prompt=data["visual_prompt"]
        )

    def _scene_rules(
            self,
            scene_title: str,
            topic: str
    ) -> str:

        if scene_title == INTRO_TITLE:
            return f"""
- This is the video INTRODUCTION
- Speak in first person as {settings.creator_name}
- Warmly welcome viewers to {settings.channel_name}
- Introduce yourself by name as {settings.creator_name}
- Hook the audience and briefly preview what this video covers about {topic}
- Sound friendly, energetic, and engaging
- Visual prompt should include channel branding for {settings.channel_name}
"""

        if scene_title == CONCLUSION_TITLE:
            return f"""
- This is the video CONCLUSION / outro
- Speak in first person as {settings.creator_name}
- Briefly recap the main takeaways about {topic}
- Thank viewers for watching {settings.channel_name}
- Invite them to like, subscribe, and comment
- End with a warm closing from {settings.creator_name}
- Visual prompt should include subscribe reminder and {settings.channel_name} branding
"""

        return """
- Deliver this scene's content clearly without host self-introduction
- Stay focused on the value of this scene for the viewer
- Match tone to the topic (teach, review, list, narrate, or persuade as needed)
"""

    async def generate(
            self,
            request: TutorialRequest,
            outlines: list[SceneOutline],
            tutorial_title: str
    ) -> list[Scene]:

        scenes: list[Scene] = []

        for outline in outlines:
            scene = await self.generate_scene(
                request=request,
                outline=outline,
                tutorial_title=tutorial_title
            )
            scenes.append(scene)

        return scenes
