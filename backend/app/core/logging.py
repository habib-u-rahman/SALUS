"""Central logging configuration for the backend.

Belongs to: shared infrastructure (app/core), used by every module.
"""

import logging

from app.core.config import settings


def configure_logging() -> None:
    """Set up root logger formatting/level. Call once, from app startup."""
    level = logging.DEBUG if settings.APP_ENV == "development" else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    )
