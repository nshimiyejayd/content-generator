import sys

from loguru import logger


def setup_logging():

    logger.remove()

    logger.add(
        sys.stdout,
        level="INFO",
        colorize=True,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level}</level> | "
            "{message}"
        )
    )

    return logger
