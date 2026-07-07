import logging
import sys

from app.backend.core.config import settings


def configure_logging() -> None:
    logging.basicConfig(
        level=settings.log_level.upper(),
        stream=sys.stdout,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )
    # Azure SDK is chatty at INFO/DEBUG about token acquisition
    logging.getLogger("azure").setLevel(logging.WARNING)
