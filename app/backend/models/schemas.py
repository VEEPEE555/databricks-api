from enum import Enum

from pydantic import BaseModel, Field


class RunLifeCycleState(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    TERMINATING = "TERMINATING"
    TERMINATED = "TERMINATED"
    SKIPPED = "SKIPPED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    BLOCKED = "BLOCKED"
    WAITING_FOR_RETRY = "WAITING_FOR_RETRY"


class RunNowRequest(BaseModel):
    """Trigger an existing Databricks Job (job may wrap a notebook, Python script,
    JAR, Spark submit task, or SQL task - whatever the job definition specifies)."""

    job_id: int
    notebook_params: dict[str, str] | None = None
    python_params: list[str] | None = None
    job_parameters: dict[str, str] | None = None
    idempotency_token: str | None = None


class SubmitTaskType(str, Enum):
    NOTEBOOK = "notebook"
    PYTHON_SCRIPT = "python_script"
    SPARK_SUBMIT = "spark_submit"


class SubmitRunRequest(BaseModel):
    """Submit a one-off run without a pre-created Job definition."""

    run_name: str
    task_type: SubmitTaskType
    existing_cluster_id: str | None = None
    new_cluster_json: dict | None = Field(
        default=None,
        description="Raw Databricks new_cluster spec, used when existing_cluster_id is omitted.",
    )

    # notebook
    notebook_path: str | None = None
    notebook_base_parameters: dict[str, str] | None = None

    # python_script
    python_file: str | None = None
    python_parameters: list[str] | None = None

    # spark_submit (arbitrary Spark application)
    spark_submit_parameters: list[str] | None = None

    timeout_seconds: int | None = None


class RunResponse(BaseModel):
    run_id: int
    run_page_url: str | None = None


class RunStatusResponse(BaseModel):
    run_id: int
    life_cycle_state: str | None = None
    result_state: str | None = None
    state_message: str | None = None
    run_page_url: str | None = None


class SqlExecuteRequest(BaseModel):
    """Run a SQL statement (e.g. against a Delta table) via a SQL warehouse."""

    statement: str
    warehouse_id: str | None = Field(
        default=None, description="Falls back to DEFAULT_SQL_WAREHOUSE_ID if omitted."
    )
    catalog: str | None = None
    schema_: str | None = Field(default=None, alias="schema")
    wait_timeout: str = "30s"

    model_config = {"populate_by_name": True}


class SqlExecuteResponse(BaseModel):
    statement_id: str
    status: str
    columns: list[str] | None = None
    rows: list[list] | None = None
