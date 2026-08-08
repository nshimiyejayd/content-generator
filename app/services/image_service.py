import asyncio
import shutil

from loguru import logger

from app.config.settings import settings
from app.images.base import ImageEngine
from app.images.factory import get_image_engine
from app.images.pexels_engine import PexelsImageEngine
from app.images.prompt_optimizer import PromptOptimizer
from app.images.validator import ImageValidator
from app.models.image import (
    ImageGenerationStatus,
    ImageSceneStatus,
    SceneImageResult,
    TutorialImageResult,
    VisualStyle,
)
from app.models.tutorial import Scene, Tutorial
from app.services.storage_service import StorageService


class ImageService:
    """Generates and stores per-scene visual assets for a video."""

    def __init__(
            self,
            storage: StorageService | None = None,
            image_engine: ImageEngine | None = None,
            prompt_optimizer: PromptOptimizer | None = None,
            validator: ImageValidator | None = None,
            max_retries: int | None = None,
            retry_delay_seconds: float | None = None,
    ):
        self.storage = storage or StorageService()
        self._image_engine = image_engine
        self.prompt_optimizer = prompt_optimizer or PromptOptimizer()
        self.validator = validator or ImageValidator(
            expected_width=settings.image_width,
            expected_height=settings.image_height,
        )
        self.max_retries = (
            max_retries
            if max_retries is not None
            else settings.image_max_retries
        )
        self.retry_delay_seconds = (
            retry_delay_seconds
            if retry_delay_seconds is not None
            else settings.image_retry_delay_seconds
        )

    @property
    def image_engine(self) -> ImageEngine:
        if self._image_engine is not None:
            return self._image_engine
        return get_image_engine()

    async def generate_for_tutorial(
            self,
            tutorial: Tutorial,
            force: bool = False,
            style: VisualStyle | None = None,
            images_per_scene: int | None = None,
    ) -> TutorialImageResult:

        selected_style = (
            style.value
            if style is not None
            else settings.image_style
        )

        if (
            images_per_scene is not None
            and isinstance(self.image_engine, PexelsImageEngine)
        ):
            self.image_engine.images_per_scene = images_per_scene

        logger.info(
            f"Generating images for video {tutorial.id} "
            f"({len(tutorial.scenes)} scenes, style={selected_style}, "
            f"force={force}, engine={getattr(self.image_engine, 'name', type(self.image_engine).__name__)})"
        )

        results: list[SceneImageResult] = []

        for index, scene in enumerate(tutorial.scenes, start=1):
            result = await self._generate_scene_image(
                tutorial=tutorial,
                scene=scene,
                scene_number=index,
                force=force,
                style=selected_style,
            )
            results.append(result)

            if result.status == ImageGenerationStatus.SUCCESS:
                scene.optimized_prompt = result.optimized_prompt
                scene.image_path = result.image_path
                scene.image_paths = list(result.image_paths)
                scene.image_status = ImageSceneStatus.COMPLETED
            elif result.status == ImageGenerationStatus.FAILED:
                scene.image_status = ImageSceneStatus.FAILED

        generated = sum(
            1 for item in results
            if item.status == ImageGenerationStatus.SUCCESS
        )
        failed = sum(
            1 for item in results
            if item.status == ImageGenerationStatus.FAILED
        )

        output = TutorialImageResult(
            tutorial_id=tutorial.id,
            style=selected_style,
            scenes=results,
            generated=generated,
            failed=failed,
        )

        self.storage.save_tutorial(tutorial)
        self.storage.save_image_manifest(output)

        logger.info(
            f"Image generation finished for {tutorial.id}: "
            f"{generated} succeeded, {failed} failed"
        )

        return output

    async def _generate_scene_image(
            self,
            tutorial: Tutorial,
            scene: Scene,
            scene_number: int,
            force: bool,
            style: str,
    ) -> SceneImageResult:

        existing_paths = self.storage.get_scene_image_paths(
            tutorial.id,
            scene_number,
        )
        primary_path = self.storage.get_scene_image_path(
            tutorial_id=tutorial.id,
            scene_number=scene_number,
        )

        if existing_paths and not force:
            logger.info(
                f"Reusing existing image(s) for scene {scene_number}: "
                f"{len(existing_paths)} file(s)"
            )
            return SceneImageResult(
                scene_number=scene_number,
                scene_title=scene.title,
                image_path=str(existing_paths[0]),
                image_paths=[str(path) for path in existing_paths],
                optimized_prompt=scene.optimized_prompt,
                layout=None,
                engine="cached",
                status=ImageGenerationStatus.SUCCESS,
            )

        if force:
            logger.info(
                f"Force regenerate: clearing images for scene {scene_number}"
            )
            self.storage.clear_scene_images(tutorial.id, scene_number)

        visual_prompt = (scene.visual_prompt or "").strip()
        if not visual_prompt and not scene.title:
            error = "Scene has no visual prompt or title"
            logger.error(f"Scene {scene_number}: {error}")
            return SceneImageResult(
                scene_number=scene_number,
                scene_title=scene.title,
                status=ImageGenerationStatus.FAILED,
                error=error,
            )

        last_error: str | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(
                    f"Rendering scene {scene_number} ({scene.title}) "
                    f"attempt {attempt}/{self.max_retries}"
                )

                if isinstance(self.image_engine, PexelsImageEngine):
                    return await self._generate_with_pexels(
                        tutorial=tutorial,
                        scene=scene,
                        scene_number=scene_number,
                        primary_path=primary_path,
                    )

                brief = await self.prompt_optimizer.optimize(
                    tutorial=tutorial,
                    scene=scene,
                    scene_number=scene_number,
                    style=style,
                )

                await asyncio.to_thread(
                    self.image_engine.generate,
                    brief,
                    primary_path,
                    channel_name=settings.channel_name,
                    creator_name=settings.creator_name,
                    tutorial_title=tutorial.title,
                    scene_number=scene_number,
                    scene_count=len(tutorial.scenes),
                    scene_title=scene.title,
                )

                engine_used = getattr(
                    self.image_engine,
                    "last_engine_used",
                    getattr(self.image_engine, "name", settings.image_engine),
                )

                await asyncio.to_thread(
                    self.validator.validate,
                    primary_path,
                )

                return SceneImageResult(
                    scene_number=scene_number,
                    scene_title=scene.title,
                    image_path=str(primary_path),
                    image_paths=[str(primary_path)],
                    optimized_prompt=brief.optimized_prompt,
                    layout=brief.layout,
                    engine=engine_used,
                    status=ImageGenerationStatus.SUCCESS,
                )

            except Exception as exc:
                last_error = str(exc)
                logger.warning(
                    f"Scene {scene_number} image attempt {attempt} failed: {exc}"
                )

                self.storage.clear_scene_images(tutorial.id, scene_number)

                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay_seconds)

        if (
            settings.image_fallback_to_slide
            and isinstance(self.image_engine, PexelsImageEngine)
        ):
            logger.warning(
                f"Pexels failed for scene {scene_number}; falling back to slide"
            )
            try:
                return await self._generate_slide_fallback(
                    tutorial=tutorial,
                    scene=scene,
                    scene_number=scene_number,
                    primary_path=primary_path,
                    style=style,
                )
            except Exception as exc:
                last_error = str(exc)

        logger.error(
            f"Scene {scene_number} ({scene.title}) image failed after "
            f"{self.max_retries} attempts: {last_error}"
        )

        return SceneImageResult(
            scene_number=scene_number,
            scene_title=scene.title,
            status=ImageGenerationStatus.FAILED,
            error=last_error,
        )

    async def _generate_with_pexels(
            self,
            *,
            tutorial: Tutorial,
            scene: Scene,
            scene_number: int,
            primary_path,
    ) -> SceneImageResult:

        engine = self.image_engine
        assert isinstance(engine, PexelsImageEngine)

        scene_dir = self.storage.get_scene_images_dir(
            tutorial.id,
            scene_number,
        )

        paths = await asyncio.to_thread(
            engine.fetch_for_scene,
            scene=scene,
            topic=tutorial.topic or tutorial.title,
            scene_dir=scene_dir,
            primary_path=primary_path,
        )

        for path in paths:
            await asyncio.to_thread(self.validator.validate, path)

        return SceneImageResult(
            scene_number=scene_number,
            scene_title=scene.title,
            image_path=str(paths[0]),
            image_paths=[str(path) for path in paths],
            search_queries=list(engine.last_search_queries),
            optimized_prompt=(
                "; ".join(engine.last_search_queries)
                if engine.last_search_queries
                else scene.visual_prompt
            ),
            layout="pexels",
            engine=engine.name,
            status=ImageGenerationStatus.SUCCESS,
        )

    async def _generate_slide_fallback(
            self,
            *,
            tutorial: Tutorial,
            scene: Scene,
            scene_number: int,
            primary_path,
            style: str,
    ) -> SceneImageResult:
        from app.images.slide_engine import EducationalSlideEngine

        slide_engine = EducationalSlideEngine(
            width=settings.image_width,
            height=settings.image_height,
        )
        brief = await self.prompt_optimizer.optimize(
            tutorial=tutorial,
            scene=scene,
            scene_number=scene_number,
            style=style,
        )
        await asyncio.to_thread(
            slide_engine.generate,
            brief,
            primary_path,
            channel_name=settings.channel_name,
            creator_name=settings.creator_name,
            tutorial_title=tutorial.title,
            scene_number=scene_number,
            scene_count=len(tutorial.scenes),
            scene_title=scene.title,
        )
        await asyncio.to_thread(self.validator.validate, primary_path)

        scene_dir = self.storage.get_scene_images_dir(
            tutorial.id,
            scene_number,
        )
        copied = scene_dir / "01.png"
        shutil.copy2(primary_path, copied)

        return SceneImageResult(
            scene_number=scene_number,
            scene_title=scene.title,
            image_path=str(primary_path),
            image_paths=[str(copied)],
            optimized_prompt=brief.optimized_prompt,
            layout=brief.layout,
            engine="slide_fallback",
            status=ImageGenerationStatus.SUCCESS,
        )
