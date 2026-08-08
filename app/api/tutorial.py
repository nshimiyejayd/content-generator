from fastapi import APIRouter, Body, HTTPException, Query

from app.models.audio import AudioGenerateRequest
from app.models.background_music import BackgroundMusicGenerateRequest
from app.models.image import ImageGenerateRequest
from app.models.response import ApiResponse
from app.models.subtitle import SubtitleGenerateRequest
from app.models.tutorial import TutorialRequest
from app.models.video import VideoGenerateRequest
from app.pipeline import TutorialPipeline
from app.services.background_music_service import BackgroundMusicService
from app.services.image_service import ImageService
from app.services.narration_service import NarrationService
from app.services.storage_service import StorageService
from app.services.subtitle_service import SubtitleService
from app.services.video_service import VideoService


router = APIRouter(
    prefix="/tutorials",
    tags=["Videos"]
)


pipeline = TutorialPipeline()
storage = StorageService()
narration_service = NarrationService(storage=storage)
image_service = ImageService(storage=storage)
video_service = VideoService(storage=storage)
subtitle_service = SubtitleService(storage=storage)
background_music_service = BackgroundMusicService(storage=storage)


@router.post("/generate")
async def generate_tutorial(
        request: TutorialRequest
):

    tutorial = await pipeline.run(request)

    return ApiResponse(
        success=True,
        message="Video content generated",
        data=tutorial.model_dump()
    )


@router.get("/{tutorial_id}")
async def get_tutorial(
        tutorial_id: str
):

    tutorial = storage.get_tutorial(tutorial_id)

    if tutorial is None:
        raise HTTPException(
            status_code=404,
            detail="Video content not found"
        )

    return ApiResponse(
        success=True,
        message="Video content retrieved",
        data=tutorial.model_dump()
    )


@router.post("/{tutorial_id}/audio")
async def generate_tutorial_audio(
        tutorial_id: str,
        force: bool = Query(
            default=False,
            description="Regenerate audio even if files already exist"
        ),
        request: AudioGenerateRequest = Body(
            default_factory=AudioGenerateRequest
        ),
):

    tutorial = storage.get_tutorial(tutorial_id)

    if tutorial is None:
        raise HTTPException(
            status_code=404,
            detail="Video content not found"
        )

    result = await narration_service.generate_for_tutorial(
        tutorial=tutorial,
        force=force or request.force,
    )

    if result.generated == 0 and result.failed > 0:
        message = "Audio generation failed for all scenes"
        success = False
    elif result.failed > 0:
        message = (
            f"Audio generated with {result.failed} failed scene(s)"
        )
        success = True
    else:
        message = "Audio generated successfully"
        success = True

    return ApiResponse(
        success=success,
        message=message,
        data=result.model_dump()
    )


@router.post("/{tutorial_id}/video")
async def generate_tutorial_video(
        tutorial_id: str,
        force: bool = Query(
            default=False,
            description="Regenerate scene and final videos"
        ),
        failed_only: bool = Query(
            default=False,
            description="Render only scenes that are not rendered yet"
        ),
        request: VideoGenerateRequest = Body(
            default_factory=VideoGenerateRequest
        ),
):

    tutorial = storage.get_tutorial(tutorial_id)

    if tutorial is None:
        raise HTTPException(
            status_code=404,
            detail="Video content not found"
        )

    result = await video_service.generate_for_tutorial(
        tutorial=tutorial,
        force=force or request.force,
        failed_only=(
            (failed_only or request.failed_only)
            and not (force or request.force)
        ),
        subtitles=request.subtitles,
        burn_in_subtitles=request.burn_in_subtitles,
        background_music=request.background_music,
        background_music_style=request.background_music_style,
        background_music_volume=request.background_music_volume,
    )

    if result.generated == 0 and result.failed > 0:
        message = "Video generation failed for all scenes"
        success = False
    elif result.failed > 0:
        message = (
            f"Video generated with {result.failed} failed scene(s)"
        )
        success = True
    else:
        message = "Video generated successfully"
        success = True

    return ApiResponse(
        success=success,
        message=message,
        data=result.model_dump()
    )


@router.post("/{tutorial_id}/background-music")
async def generate_tutorial_background_music(
        tutorial_id: str,
        force: bool = Query(
            default=False,
            description="Regenerate background music even if it already exists",
        ),
        request: BackgroundMusicGenerateRequest = Body(
            default_factory=BackgroundMusicGenerateRequest
        ),
):

    tutorial = storage.get_tutorial(tutorial_id)

    if tutorial is None:
        raise HTTPException(
            status_code=404,
            detail="Video content not found"
        )

    result = await background_music_service.generate_for_tutorial(
        tutorial=tutorial,
        force=force or request.force,
        style=request.style,
        volume=request.volume,
    )

    if result.status != "success":
        return ApiResponse(
            success=False,
            message="Background music generation failed",
            data=result.model_dump(),
        )

    return ApiResponse(
        success=True,
        message="Background music generated successfully",
        data=result.model_dump(),
    )


@router.post("/{tutorial_id}/subtitles")
async def generate_tutorial_subtitles(
        tutorial_id: str,
        force: bool = Query(
            default=False,
            description="Regenerate subtitle files even if they exist"
        ),
        burn_in: bool | None = Query(
            default=None,
            description="Burn captions into the final MP4"
        ),
        request: SubtitleGenerateRequest = Body(
            default_factory=SubtitleGenerateRequest
        ),
):

    tutorial = storage.get_tutorial(tutorial_id)

    if tutorial is None:
        raise HTTPException(
            status_code=404,
            detail="Video content not found"
        )

    should_force = force or request.force
    should_burn = (
        burn_in if burn_in is not None else request.burn_in
    )

    result = subtitle_service.generate_for_tutorial(
        tutorial,
        force=should_force,
        burn_in=should_burn,
    )

    if result.generated == 0 and result.failed > 0:
        message = "Subtitle generation failed for all scenes"
        success = False
    elif result.failed > 0:
        message = (
            f"Subtitles generated with {result.failed} failed scene(s)"
        )
        success = True
    else:
        message = "Subtitles generated successfully"
        success = True

    return ApiResponse(
        success=success,
        message=message,
        data=result.model_dump()
    )


@router.post("/{tutorial_id}/images")
async def generate_tutorial_images(
        tutorial_id: str,
        force: bool = Query(
            default=False,
            description="Regenerate images even if files already exist"
        ),
        request: ImageGenerateRequest = Body(
            default_factory=ImageGenerateRequest
        ),
):

    tutorial = storage.get_tutorial(tutorial_id)

    if tutorial is None:
        raise HTTPException(
            status_code=404,
            detail="Video content not found"
        )

    should_force = force or request.force

    result = await image_service.generate_for_tutorial(
        tutorial=tutorial,
        force=should_force,
        style=request.style,
        images_per_scene=request.images_per_scene,
    )

    if result.generated == 0 and result.failed > 0:
        message = "Image generation failed for all scenes"
        success = False
    elif result.failed > 0:
        message = (
            f"Images generated with {result.failed} failed scene(s)"
        )
        success = True
    else:
        message = "Images generated successfully"
        success = True

    return ApiResponse(
        success=success,
        message=message,
        data=result.model_dump()
    )
