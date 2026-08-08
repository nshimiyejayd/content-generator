from fastapi import APIRouter

from app.models.response import ApiResponse


router = APIRouter(
    prefix="/health",
    tags=["Health"]
)


@router.get("")
def health():

    return ApiResponse(
        success=True,
        message="AI service is running"
    )
