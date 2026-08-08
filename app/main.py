from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.config.logging import setup_logging
from app.config.settings import settings
from app.exceptions.handlers import global_exception_handler


logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info(
        f"Starting {settings.app_name}"
    )

    yield

    logger.info(
        "Application stopped"
    )


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan
)


app.include_router(
    api_router
)


app.add_exception_handler(
    Exception,
    global_exception_handler
)
