"""Generates a stub FastAPI route for every entry in app/common/endpoint_registry.py.

These are the same "loanIq/api/v1/endpointN" placeholders the Streamlit API
Console's dropdown lists - registering them here (rather than only listing
them client-side) means they show up in the real OpenAPI spec, so the
Swagger-based API Reference page and the Console's dropdown always describe
the same set of endpoints. Each stub echoes back its configured
response_template, so consumers can test against a representative mock
shape before the real implementation (and proc_mapping) exists. Replace/
extend the registry and both pick up the change automatically.

Intentionally left unauthenticated (unlike app/backend/api/routes/databricks.py)
so they're testable from the Console without a real PingFederate token while
they're still placeholders; add `Depends(verify_token)` once a route here is
replaced by a real implementation.
"""

from typing import Any

from fastapi import APIRouter, Body

from app.common.endpoint_registry import ENDPOINTS

router = APIRouter(tags=["placeholder"])


def _make_handler(label: str, proc_mapping: str, request_template: dict, response_template: dict):
    examples = [request_template] if request_template else None

    def handler(payload: dict[str, Any] | None = Body(default=None, examples=examples)):
        return response_template

    handler.__doc__ = (
        f"Placeholder for '{label}'. Maps to backend procedure/job "
        f"`{proc_mapping}` (TBD) once implemented; currently returns its "
        f"configured response_template regardless of the request payload."
    )
    return handler


for _ep in ENDPOINTS:
    router.add_api_route(
        _ep.path,
        _make_handler(_ep.label, _ep.proc_mapping, _ep.request_template, _ep.response_template),
        methods=[_ep.method],
        summary=_ep.label,
        description=f"Maps to backend procedure/job: `{_ep.proc_mapping}` (TBD)",
    )
