import os

import httpx

# Both services run in the same container (see entrypoint.sh), so
# *server-side* calls from this Streamlit process reach the backend at
# localhost.
BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")

# The URL the user's *browser* can reach the backend at (used for the
# embedded Swagger UI iframe). Locally this is the same as BACKEND_URL since
# both run on the developer's machine; on ARO it must be the externally
# reachable API Route hostname (deployment/templates/route-api.yaml, host set
# via route.apiHost), since the browser is outside the pod's network namespace.
PUBLIC_API_BASE_URL = os.environ.get("PUBLIC_API_BASE_URL", BACKEND_URL)

TIMEOUT = httpx.Timeout(30.0, read=300.0)


def call_endpoint(method: str, path: str, token: str | None, payload: dict | None) -> httpx.Response:
    """Fires an arbitrary request at the backend - used by the API Console
    page, which lets the user pick any registered endpoint, edit its JSON
    payload, and send it with a bearer token entered in the UI."""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return httpx.request(
        method,
        f"{BACKEND_URL}{path}",
        headers=headers,
        json=payload,
        timeout=TIMEOUT,
    )
