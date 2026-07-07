"""Single source of truth for the "placeholder" endpoint list: both the
Streamlit API Console's dropdown (app/frontend/Home_Page.py) and the
backend's stub routes (app/backend/api/routes/placeholder.py) read from this
list, so the console and the Swagger reference page always show the same
endpoints.

This is a scaffold: 10 generic loanIq/api/v1/endpointN entries stand in
until the real endpoint list (Databricks, LoanIQ, or otherwise) is
finalized. Each entry is meant to be filled in / edited later:

- proc_mapping: the backend procedure/job/notebook this endpoint will
  eventually invoke - currently a TBD placeholder per endpoint.
- request_template: the JSON shape (with example values) the Console's
  hand-fill form is generated from.
- response_template: the JSON the stub route echoes back, so consumers can
  test against a representative mock response shape before the real
  implementation exists.

Swap or extend this list - both the Console and the stub routes pick up
changes automatically, no other code needs to change.
"""

from dataclasses import dataclass, field


@dataclass
class EndpointDef:
    label: str
    method: str
    path: str
    proc_mapping: str = ""
    request_template: dict = field(default_factory=dict)
    response_template: dict = field(default_factory=dict)


ENDPOINTS: list[EndpointDef] = [
    EndpointDef(
        label=f"loanIq/api/v1/endpoint{i}",
        method="POST",
        path=f"/loanIq/api/v1/endpoint{i}",
        proc_mapping=f"TBD_PROC_{i}",
        request_template={
            "example_field": "sample_value",
            "id": i,
            "note": "placeholder payload - replace once the real endpoint contract is defined",
        },
        response_template={
            "result": "ok",
            "id": i,
            "data": {"placeholder": True},
        },
    )
    for i in range(1, 11)
]
