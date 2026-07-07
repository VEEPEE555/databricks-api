from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/healthz")
def liveness() -> dict:
    """Liveness probe - process is up."""
    return {"status": "ok"}


@router.get("/readyz")
def readiness() -> dict:
    """Readiness probe - kept dependency-free so it doesn't fail on a slow
    Databricks token refresh; the /databricks endpoints surface auth errors
    directly to the caller instead."""
    return {"status": "ready"}
