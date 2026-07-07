from databricks.sdk import WorkspaceClient
from databricks.sdk.service.jobs import (
    NotebookTask,
    SparkPythonTask,
    SparkSubmitTask,
    SubmitTask,
)
from databricks.sdk.service.sql import StatementState

from app.backend.core.config import settings
from app.backend.models.schemas import (
    RunNowRequest,
    RunResponse,
    RunStatusResponse,
    SqlExecuteRequest,
    SqlExecuteResponse,
    SubmitRunRequest,
    SubmitTaskType,
)
from app.backend.services.auth import token_provider


def get_workspace_client() -> WorkspaceClient:
    """Builds a WorkspaceClient authenticated with a freshly-checked Azure AD
    token obtained via Workload Identity Federation (see services/auth.py).

    Constructing the client itself makes no network call, so doing this per
    request is cheap; it guarantees each call uses a non-expired token."""
    return WorkspaceClient(host=settings.databricks_host, token=token_provider.get_token())


def run_now(req: RunNowRequest) -> RunResponse:
    client = get_workspace_client()
    waiter = client.jobs.run_now(
        job_id=req.job_id,
        notebook_params=req.notebook_params,
        python_params=req.python_params,
        job_parameters=req.job_parameters,
        idempotency_token=req.idempotency_token,
    )
    return RunResponse(run_id=waiter.run_id, run_page_url=None)


def submit_run(req: SubmitRunRequest) -> RunResponse:
    client = get_workspace_client()

    task = SubmitTask(
        task_key="api-triggered-task",
        existing_cluster_id=req.existing_cluster_id,
        new_cluster=req.new_cluster_json,
    )

    if req.task_type == SubmitTaskType.NOTEBOOK:
        task.notebook_task = NotebookTask(
            notebook_path=req.notebook_path,
            base_parameters=req.notebook_base_parameters,
        )
    elif req.task_type == SubmitTaskType.PYTHON_SCRIPT:
        task.spark_python_task = SparkPythonTask(
            python_file=req.python_file,
            parameters=req.python_parameters,
        )
    elif req.task_type == SubmitTaskType.SPARK_SUBMIT:
        task.spark_submit_task = SparkSubmitTask(parameters=req.spark_submit_parameters)

    waiter = client.jobs.submit(
        run_name=req.run_name,
        tasks=[task],
        timeout_seconds=req.timeout_seconds,
    )
    run = client.jobs.get_run(waiter.run_id)
    return RunResponse(run_id=waiter.run_id, run_page_url=run.run_page_url)


def get_run_status(run_id: int) -> RunStatusResponse:
    client = get_workspace_client()
    run = client.jobs.get_run(run_id)
    state = run.state
    return RunStatusResponse(
        run_id=run_id,
        life_cycle_state=state.life_cycle_state.value if state and state.life_cycle_state else None,
        result_state=state.result_state.value if state and state.result_state else None,
        state_message=state.state_message if state else None,
        run_page_url=run.run_page_url,
    )


def execute_sql(req: SqlExecuteRequest) -> SqlExecuteResponse:
    client = get_workspace_client()
    warehouse_id = req.warehouse_id or settings.default_sql_warehouse_id
    if not warehouse_id:
        raise ValueError("warehouse_id must be supplied or DEFAULT_SQL_WAREHOUSE_ID must be configured")

    result = client.statement_execution.execute_statement(
        statement=req.statement,
        warehouse_id=warehouse_id,
        catalog=req.catalog,
        schema=req.schema_,
        wait_timeout=req.wait_timeout,
    )

    columns = None
    rows = None
    if result.manifest and result.manifest.schema:
        columns = [col.name for col in result.manifest.schema.columns]
    if result.result and result.result.data_array is not None:
        rows = result.result.data_array

    status = result.status.state.value if result.status and result.status.state else StatementState.PENDING.value

    return SqlExecuteResponse(
        statement_id=result.statement_id,
        status=status,
        columns=columns,
        rows=rows,
    )
