from fastapi import APIRouter

from app.api.health import router as health_router
from app.api.tutorial import router as tutorial_router


api_router = APIRouter()

api_router.include_router(
    health_router
)

api_router.include_router(
    tutorial_router
)