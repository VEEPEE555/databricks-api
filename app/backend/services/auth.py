"""Acquires Azure AD tokens for Azure Databricks using Workload Identity Federation.

On ARO, pods carry no VM-based Managed Identity (they aren't Azure VMs), so we use
Azure AD Workload Identity Federation instead: the azure-workload-identity mutating
webhook (must be installed on the ARO cluster) projects a Kubernetes service-account
token into the pod and injects AZURE_CLIENT_ID / AZURE_TENANT_ID /
AZURE_FEDERATED_TOKEN_FILE env vars based on annotations on the pod's ServiceAccount
(see deployment/templates/serviceaccount.yaml). azure-identity's DefaultAzureCredential picks
those up automatically and exchanges the federated token for an Azure AD token -
no client secret is ever stored.
"""

import threading
import time

from azure.core.credentials import AccessToken
from azure.identity import DefaultAzureCredential

from app.backend.core.config import settings

_TOKEN_REFRESH_MARGIN_SECONDS = 60


class DatabricksAzureTokenProvider:
    """Thread-safe, lazily-refreshing Azure AD token provider for Databricks."""

    def __init__(self) -> None:
        self._credential = DefaultAzureCredential()
        self._scope = f"{settings.databricks_aad_resource_id}/.default"
        self._lock = threading.Lock()
        self._token: AccessToken | None = None

    def get_token(self) -> str:
        with self._lock:
            if self._token is None or self._token.expires_on - _TOKEN_REFRESH_MARGIN_SECONDS < time.time():
                self._token = self._credential.get_token(self._scope)
            return self._token.token


# Module-level singleton so the credential (and its cached token) is reused
# across requests instead of re-authenticating on every call.
token_provider = DatabricksAzureTokenProvider()
