from fastapi import FastAPI

from app.backend.api.routes import databricks, health, placeholder
from app.backend.core.config import settings
from app.backend.core.logging import configure_logging

configure_logging()

app = FastAPI(
    title=settings.app_name,
    description=(
        "Triggers Azure Databricks work (Jobs, one-off notebook/script/Spark-"
        "application runs, and SQL against Delta tables) on demand. "
        "Endpoints under /api/v1/databricks require an OAuth2 bearer token "
        "issued by PingFederate."
    ),
    version="0.1.0",
)

app.include_router(health.router)
app.include_router(databricks.router)
app.include_router(placeholder.router)
