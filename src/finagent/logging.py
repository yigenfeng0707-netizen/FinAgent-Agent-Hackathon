"""结构化日志（loguru）。"""
from __future__ import annotations

import sys

from loguru import logger

from .config import get_settings


def setup_logging() -> None:
    settings = get_settings()
    logger.remove()
    logger.add(
        sys.stdout,
        level=settings.log_level,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        ),
        backtrace=True,
        diagnose=settings.app_env != "production",
    )
    logger.add(
        "data/logs/finagent.log",
        level="DEBUG",
        rotation="50 MB",
        retention="14 days",
        compression="zip",
    )


__all__ = ["logger", "setup_logging"]
