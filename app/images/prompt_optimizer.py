from loguru import logger

import asyncio

from app.config.settings import settings
from app.models.image import VisualBrief
from app.models.tutorial import Scene, Tutorial
from app.services.ollama_service import OllamaService


class PromptOptimizer:
    """Turns a scene visual_prompt into a structured slide brief."""

    def __init__(
            self,
            ollama: OllamaService | None = None,
            enabled: bool | None = None,
            timeout_seconds: float | None = None,
    ):
        self.enabled = (
            enabled
            if enabled is not None
            else settings.image_optimizer_enabled
        )
        self.ollama = ollama or OllamaService()
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else settings.image_optimizer_timeout_seconds
        )

    async def optimize(
            self,
            tutorial: Tutorial,
            scene: Scene,
            scene_number: int,
            style: str,
    ) -> VisualBrief:

        if not self.enabled:
            logger.debug(
                f"Prompt optimizer disabled; using local brief "
                f"for scene {scene_number}"
            )
            return self._fallback_brief(tutorial, scene, style)

        prompt = f"""
You are a visual director for the YouTube channel {settings.channel_name}.

Convert the scene into a structured on-screen slide brief for a local slide renderer.
Respond with JSON only. No markdown.

Video title: {tutorial.title}
Topic: {tutorial.topic}
Audience: {tutorial.level}
Host: {settings.creator_name}
Channel: {settings.channel_name}
Scene number: {scene_number}
Scene title: {scene.title}
Narration: {scene.narration}
Visual prompt: {scene.visual_prompt}
Requested style: {style}

Return this exact JSON shape:
{{
  "layout": "intro|concept|code|split|grid|conclusion",
  "headline": "short powerful headline",
  "subheadline": "optional supporting line",
  "bullets": ["point 1", "point 2", "point 3"],
  "code_blocks": [
    {{"label": "Example", "code": "int age = 25;"}}
  ],
  "badges": ["tag1", "tag2"],
  "callout": "optional CTA or tip",
  "emphasis": "optional one-line emphasis",
  "style": "{style}",
  "optimized_prompt": "one detailed sentence describing the final visual"
}}

Rules:
- If scene title is Introduction, layout must be intro
- If scene title is Conclusion, layout must be conclusion
- Use code layout when code examples matter
- Use split for before vs after / compare / pros vs cons
- Use grid for types, categories, or 4 key points
- Keep headline under 8 words
- Keep each bullet under 12 words
- Prefer concrete, readable content over decorative fluff
- Include {settings.channel_name} / {settings.creator_name} branding cues only for intro and conclusion
"""

        try:
            data = await asyncio.wait_for(
                self.ollama.generate_json(prompt),
                timeout=self.timeout_seconds,
            )
            brief = VisualBrief(**data)
            brief.style = style
            brief.layout = self._normalize_layout(
                brief.layout,
                scene.title,
            )
            if not brief.optimized_prompt:
                brief.optimized_prompt = self._fallback_prompt(scene, style)
            return brief
        except Exception as exc:
            logger.warning(
                f"Prompt optimizer failed for scene {scene_number}: "
                f"{type(exc).__name__}: {exc or 'timed out or unavailable'}. "
                "Using fallback brief."
            )
            return self._fallback_brief(tutorial, scene, style)

    def _normalize_layout(
            self,
            layout: str,
            scene_title: str,
    ) -> str:

        title = scene_title.strip().lower()
        if title == "introduction":
            return "intro"
        if title == "conclusion":
            return "conclusion"

        allowed = {"intro", "concept", "code", "split", "grid", "conclusion"}
        normalized = (layout or "concept").strip().lower()
        return normalized if normalized in allowed else "concept"

    def _fallback_brief(
            self,
            tutorial: Tutorial,
            scene: Scene,
            style: str,
    ) -> VisualBrief:

        title = scene.title.strip().lower()
        if title == "introduction":
            layout = "intro"
            bullets = [
                f"Welcome to {settings.channel_name}",
                f"Hosted by {settings.creator_name}",
                f"Today: {tutorial.topic}",
            ]
            callout = "Let's get started"
        elif title == "conclusion":
            layout = "conclusion"
            bullets = [
                "Recap the key takeaways",
                "Thanks for watching",
                f"Follow {settings.channel_name} for more",
            ]
            callout = "Like, subscribe, and comment"
        elif any(token in (scene.visual_prompt + scene.narration).lower()
                 for token in ("code", "int ", "string", "boolean", "syntax")):
            layout = "code"
            bullets = self._bullets_from_text(scene)
            callout = None
        elif any(token in scene.visual_prompt.lower()
                 for token in ("valid", "invalid", "vs", "split", "compare")):
            layout = "split"
            bullets = self._bullets_from_text(scene, limit=6)
            callout = None
        elif any(token in scene.visual_prompt.lower()
                 for token in ("table", "types", "grid", "categories")):
            layout = "grid"
            bullets = self._bullets_from_text(scene, limit=4)
            callout = None
        else:
            layout = "concept"
            bullets = self._bullets_from_text(scene)
            callout = None

        code_blocks = []
        if layout == "code":
            code_blocks = [
                {
                    "label": "Example",
                    "code": self._extract_code_hint(scene),
                }
            ]

        return VisualBrief(
            layout=layout,
            headline=scene.title,
            subheadline=tutorial.title,
            bullets=bullets,
            code_blocks=code_blocks,
            badges=[tutorial.level, tutorial.topic],
            callout=callout,
            emphasis=None,
            style=style,
            optimized_prompt=self._fallback_prompt(scene, style),
        )

    def _bullets_from_text(
            self,
            scene: Scene,
            limit: int = 4,
    ) -> list[str]:

        text = scene.narration.replace("!", ".").replace("?", ".")
        parts = [part.strip() for part in text.split(".") if part.strip()]
        bullets = [self._clip(part, 70) for part in parts[:limit]]
        if bullets:
            return bullets

        prompt_parts = [
            part.strip()
            for part in scene.visual_prompt.replace(";", ".").split(".")
            if part.strip()
        ]
        return [self._clip(part, 70) for part in prompt_parts[:limit]] or [
            scene.title
        ]

    def _extract_code_hint(
            self,
            scene: Scene,
    ) -> str:

        for chunk in (scene.visual_prompt, scene.narration):
            if "int " in chunk or "String " in chunk or "boolean " in chunk:
                # Pull a short representative snippet when present.
                for token in [
                    "int age = 25;",
                    "String name = \"Damas\";",
                    "boolean isStudent;",
                    "int age;",
                ]:
                    if token.split()[0] in chunk:
                        return token
        return "int age = 25;"

    def _fallback_prompt(
            self,
            scene: Scene,
            style: str,
    ) -> str:

        return (
            f"{style.replace('_', ' ')} YouTube scene visual for "
            f"'{scene.title}': {scene.visual_prompt}"
        )

    def _clip(
            self,
            text: str,
            max_chars: int,
    ) -> str:

        text = " ".join(text.split())
        if len(text) <= max_chars:
            return text
        return text[: max_chars - 1].rstrip() + "…"
