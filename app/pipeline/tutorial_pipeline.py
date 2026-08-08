from datetime import datetime, timezone
from uuid import uuid4

from loguru import logger

from app.models.tutorial import Tutorial, TutorialRequest
from app.pipeline.planning_agent import PlanningAgent
from app.pipeline.scene_generator import SceneGenerator
from app.pipeline.script_generator import ScriptGenerator
from app.services.ollama_service import OllamaService
from app.services.storage_service import StorageService


class TutorialPipeline:

    def __init__(self):
        ollama = OllamaService()

        self.planning_agent = PlanningAgent(ollama)
        self.scene_generator = SceneGenerator(ollama)
        self.script_generator = ScriptGenerator(ollama)
        self.storage = StorageService()

    async def run(
            self,
            request: TutorialRequest
    ) -> Tutorial:

        logger.info(
            f"Starting content pipeline for: {request.topic}"
        )

        plan = await self.planning_agent.plan(request)

        outlines = await self.scene_generator.generate(
            request=request,
            plan=plan
        )

        scenes = await self.script_generator.generate(
            request=request,
            outlines=outlines,
            tutorial_title=plan.title
        )

        tutorial = Tutorial(
            id=str(uuid4()),
            title=plan.title,
            topic=request.topic,
            level=request.level,
            duration_minutes=request.duration_minutes,
            scenes=scenes,
            created_at=datetime.now(timezone.utc).isoformat()
        )

        path = self.storage.save_tutorial(tutorial)

        logger.info(
            f"Video content saved to: {path}"
        )

        return tutorial
