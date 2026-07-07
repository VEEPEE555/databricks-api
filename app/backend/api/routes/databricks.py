import logging

from fastapi import APIRouter, Depends, HTTPException
from databricks.sdk.errors import DatabricksError

from app.backend.api.deps import verify_token
from app.backend.models.schemas import (
    RunNowRequest,
    RunResponse,
    RunStatusResponse,
    SqlExecuteRequest,
    SqlExecuteResponse,
    SubmitRunRequest,
)
from app.backend.services import databricks_client

logger = logging.getLogger(__name__)

# Every endpoint below takes `claims: dict = Depends(verify_token)`, requiring
# a valid PingFederate-issued bearer token (see app/backend/api/deps.py).
router = APIRouter(prefix="/api/v1/databricks", tags=["databricks"])


@router.post(
    "/jobs/run-now",
    response_model=RunResponse,
    status_code=202,
    summary="Run an existing Databricks Job",
)
def trigger_job(req: RunNowRequest, claims: dict = Depends(verify_token)) -> RunResponse:
    """Trigger an existing Databricks Job (job_id). The job definition decides
    what actually runs - notebook, Python script, JAR, Spark submit, or SQL task."""
    logger.info("run-now job_id=%s requested by sub=%s", req.job_id, claims.get("sub"))
    try:
        return databricks_client.run_now(req)
    except DatabricksError as exc:
        logger.exception("run-now failed for job_id=%s", req.job_id)
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post(
    "/runs/submit",
    response_model=RunResponse,
    status_code=202,
    summary="Submit a one-off notebook / Python script / Spark application run",
)
def submit_run(req: SubmitRunRequest, claims: dict = Depends(verify_token)) -> RunResponse:
    """Submit a one-off run (notebook, Python script, or Spark application)
    without needing a pre-created Job definition."""
    logger.info("submit run_name=%s requested by sub=%s", req.run_name, claims.get("sub"))
    try:
        return databricks_client.submit_run(req)
    except DatabricksError as exc:
        logger.exception("submit failed for run_name=%s", req.run_name)
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get(
    "/runs/{run_id}",
    response_model=RunStatusResponse,
    summary="Get the status of a run",
)
def get_run_status(run_id: int, claims: dict = Depends(verify_token)) -> RunStatusResponse:
    """Poll the lifecycle/result state of a run started via run-now or submit."""
    try:
        return databricks_client.get_run_status(run_id)
    except DatabricksError as exc:
        logger.exception("get_run_status failed for run_id=%s", run_id)
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post(
    "/sql/execute",
    response_model=SqlExecuteResponse,
    summary="Run a SQL statement against a Delta table",
)
def execute_sql(req: SqlExecuteRequest, claims: dict = Depends(verify_token)) -> SqlExecuteResponse:
    """Run a SQL statement (e.g. against a Delta table) via a Databricks SQL warehouse."""
    logger.info("sql execute requested by sub=%s", claims.get("sub"))
    try:
        return databricks_client.execute_sql(req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except DatabricksError as exc:
        logger.exception("execute_sql failed")
        raise HTTPException(status_code=502, detail=str(exc)) from exc
