from __future__ import annotations

import logging
import time
from contextlib import contextmanager

from app.core.config import get_settings


def configure_logging() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


@contextmanager
def log_timing(logger: logging.Logger, label: str):
    start = time.perf_counter()
    logger.info("%s started", label)
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        logger.info("%s finished in %.2fs", label, elapsed)
