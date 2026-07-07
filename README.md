# mco-databricks-api

FastAPI backend + Streamlit UI that trigger Azure Databricks work (existing
Jobs, one-off notebook/script/Spark-application runs, and SQL against Delta
tables) on demand. Ships as a single image, one pod, one container running
both services (`entrypoint.sh` starts uvicorn and Streamlit together),
deployed to Azure Red Hat OpenShift (ARO) via Helm, authenticating to Azure
Databricks via **Azure AD Workload Identity Federation** — no Databricks PAT
or stored secret.

## Why Workload Identity Federation, not "Managed Identity"

Classic Azure Managed Identity is bound to an Azure VM/VMSS instance. ARO
pods aren't VMs, so there is no MSI endpoint to call. The ARO-native
equivalent is **Azure AD Workload Identity Federation**: the
[azure-workload-identity](https://azure.github.io/azure-workload-identity/)
mutating webhook (install it on the ARO cluster — it's not ARO-exclusive,
just needs an OIDC-issuer-enabled cluster) projects a Kubernetes
service-account token into the pod and injects `AZURE_CLIENT_ID` /
`AZURE_TENANT_ID` / `AZURE_FEDERATED_TOKEN_FILE` based on annotations on the
pod's ServiceAccount (`deployment/templates/serviceaccount.yaml`). `azure-identity`'s
`DefaultAzureCredential` (used in [app/backend/services/auth.py](app/backend/services/auth.py))
picks these up automatically and exchanges the federated token for a short-lived
Azure AD token scoped to the Azure Databricks resource — that token is passed
as the bearer token to the Databricks SDK.

Setup you need to do once outside this repo:
1. Install the azure-workload-identity webhook on the ARO cluster.
2. Create/choose an Azure AD app registration; add a **federated credential**
   trusting subject `system:serviceaccount:<namespace>:mco-databricks-api`
   and the cluster's OIDC issuer URL.
3. Grant that app registration access in the Databricks workspace (add as a
   workspace user/service principal with the permissions needed for the Jobs
   and SQL it will run) — and Unity Catalog grants if applicable.
4. Fill in `serviceAccount.azureClientId` / `azureTenantId` and
   `config.databricksHost` in the relevant `deployment/values-<env>.yaml`.

## Inbound auth: PingFederate

Calls into this API are secured separately from the outbound Databricks
call: every `/api/v1/databricks/*` endpoint requires a valid OAuth2/OIDC
bearer token issued by PingFederate.

```
Client (Streamlit UI / script / another service)
  --(gets access_token from PingFederate)-->
  --(Authorization: Bearer <token>)--> FastAPI (validates via JWKS) --(Azure AD Workload Identity)--> Databricks
```

- **Token acquisition is the caller's responsibility** — this scaffold does
  not implement a PingFederate client/login flow (client-credentials,
  authorization-code, etc.). Whatever calls the API (the Streamlit UI's
  backend, curl, another service) must obtain its own token from
  PingFederate and send it as `Authorization: Bearer <token>`.
- **Token validation** happens in [app/backend/api/deps.py](app/backend/api/deps.py)
  (`verify_token`): fetches PingFederate's public signing keys from its JWKS
  endpoint (`PINGFED_JWKS_URL`, cached for `PINGFED_JWKS_CACHE_SECONDS`),
  verifies the signature, expiry, `iss` (`PINGFED_ISSUER`), and `aud`
  (`PINGFED_AUDIENCE`), and optionally a required `scope`
  (`PINGFED_REQUIRED_SCOPE`). Every route in
  [app/backend/api/routes/databricks.py](app/backend/api/routes/databricks.py)
  depends on it and gets the token claims injected (used for audit logging
  of `sub`). `/healthz` and `/readyz` stay unauthenticated for probes.
- Set `config.pingfed.jwksUrl`, `config.pingfed.issuer`, and
  `config.pingfed.audience` in the relevant `deployment/values-<env>.yaml`
  (and `.env` locally) to your PingFederate environment's values before
  deploying — they default to placeholders that will reject every request.

## Streamlit UI: two pages

**Home Page / API Console** (`app/frontend/Home_Page.py`, the main page —
the sidebar nav label comes from this filename, hence the naming) — a
generic, config-driven request tester:
1. Enter a bearer token (sent as `Authorization: Bearer <token>` on every
   request from this page).
2. Pick an endpoint from the dropdown, sourced from
   `app/common/endpoint_registry.py` — currently 10 placeholder entries
   (`loanIq/api/v1/endpoint1` … `endpoint10`) standing in until the real
   endpoint list is finalized. Each entry carries a `proc_mapping` (the
   backend procedure/job it will eventually call - currently `TBD_PROC_N`),
   a `request_template`, and a `response_template`. Add/replace entries
   there and both this page and the backend's stub routes
   (`app/backend/api/routes/placeholder.py`) pick them up automatically —
   no other code changes needed.
3. The request payload is a **hand-fill form**, generated from the selected
   endpoint's `request_template` (one input per field, widget type inferred
   from the template's value type — text/number/checkbox/nested-JSON). The
   generated JSON is previewed live as you fill it in.
4. "Send request" fires it at the backend and shows the status code and
   response body — for these placeholders, that's the endpoint's configured
   `response_template`, so consumers can test against a representative mock
   shape before the real implementation exists.

**API Reference** (`app/frontend/pages/1_API_Reference.py`) — embeds the
backend's real, auto-generated Swagger UI (`/docs`) in an iframe — same
interactive spec, same "Try it out" / "Authorize" flow, always in sync
with the actual endpoints since it's generated from FastAPI's OpenAPI schema
rather than hand-maintained.

The iframe `src` is loaded by the **user's browser**, not the Streamlit
server process, so it needs a browser-reachable URL — set via
`PUBLIC_API_BASE_URL`, which is distinct from `BACKEND_URL`:

| Variable | Used by | Local dev | ARO |
|---|---|---|---|
| `BACKEND_URL` | Streamlit's server-side Python (`app/frontend/utils/api_client.py`) to call the backend | `http://localhost:8000` | `http://localhost:8000` (same container) |
| `PUBLIC_API_BASE_URL` | The user's browser, to load the embedded Swagger UI iframe | `http://localhost:8000` (same machine) | the external API Route hostname (`route.apiHost` in `deployment/values-<env>.yaml`, or OpenShift's auto-generated one), e.g. `https://mco-databricks-api-api-<namespace>.apps.<cluster-domain>` |

## Layout

```
Dockerfile                  Single image: both services, build context is repo root
entrypoint.sh                Starts uvicorn + Streamlit together; container exits if either dies
Jenkinsfile                  CI/CD pipeline: test, build+push the image, helm deploy to ARO
app/
  backend/                 FastAPI service
    main.py                App entrypoint
    api/routes/
      health.py             /healthz, /readyz
      databricks.py          /api/v1/databricks/* endpoints
    core/
      config.py             pydantic-settings (env-driven)
      logging.py
    services/
      auth.py                Azure AD token provider (workload identity)
      databricks_client.py   Wraps databricks-sdk WorkspaceClient calls
    models/schemas.py        Request/response models
  common/
    endpoint_registry.py     Shared placeholder endpoint list (label, method, path, proc_mapping, request/response templates)
  frontend/                 Streamlit UI
    Home_Page.py             Main page: API Console (its filename is the sidebar nav label)
    pages/
      1_API_Reference.py     Embeds the backend's live Swagger UI (/docs)
    utils/
      api_client.py           Generic call_endpoint() HTTP client
      form_builder.py         Generates hand-fill form widgets from a request_template
      branding.py              Shared page header / theme / light CSS polish
deployment/                 Helm chart (no separate "openshift/" folder)
  Chart.yaml
  values-dev.yaml / values-int.yaml / values-uat.yaml / values-prod.yaml
  templates/
    _helpers.tpl              Shared name template
    serviceaccount.yaml       Workload identity annotations
    configmap.yaml            Non-secret runtime config
    deployment.yaml           One pod, one container (both services)
    service.yaml               Exposes both container ports
    route-api.yaml / route-ui.yaml
requirements/
  backend.txt / frontend.txt / dev.txt
tests/
```

## API surface

| Endpoint | Auth | Purpose |
|---|---|---|
| `POST /api/v1/databricks/jobs/run-now` | Bearer (PingFed) | Trigger an existing Job (job_id) — job definition decides what runs: notebook, script, JAR, Spark submit, or SQL task |
| `POST /api/v1/databricks/runs/submit` | Bearer (PingFed) | One-off run, no Job definition needed: `notebook`, `python_script`, or `spark_submit` task types |
| `GET /api/v1/databricks/runs/{run_id}` | Bearer (PingFed) | Poll run status |
| `POST /api/v1/databricks/sql/execute` | Bearer (PingFed) | Run a SQL statement against a Delta table via a SQL warehouse |
| `GET /healthz`, `GET /readyz` | none | Probes |
| `{METHOD} /loanIq/api/v1/endpoint1` … `endpoint10` | none (placeholder) | Stub routes generated from `app/common/endpoint_registry.py`; return each entry's `response_template` |

## Local development

```bash
python -m venv .venv && . .venv/Scripts/activate   # or source .venv/bin/activate
pip install -r requirements/dev.txt
cp .env.example .env   # fill in DATABRICKS_HOST; az login for local Azure AD auth

uvicorn app.backend.main:app --reload --port 8000
streamlit run app/frontend/Home_Page.py   # in a second shell
```

Locally, `DefaultAzureCredential` falls back to your `az login` session (or
env-var service principal credentials) since there's no workload identity
webhook on your laptop.

## Build & push the image

```bash
docker build -t <registry>/mco-databricks-api:latest .
docker push <registry>/mco-databricks-api:latest
```

## Deploy to ARO (Helm)

`deployment/` is a Helm chart; one values file per environment.

```bash
oc login <cluster-api-url> --token=<token>

helm upgrade --install mco-databricks-api deployment/ \
  -f deployment/values-dev.yaml \
  --set image.tag=<your-pushed-tag> \
  --namespace mco-databricks-api-dev \
  --create-namespace
```

Swap `values-dev.yaml` for `values-int.yaml` / `values-uat.yaml` /
`values-prod.yaml` (and the matching `--namespace`) to deploy to another
environment. Fill in each file's `serviceAccount.azure*`,
`config.databricksHost`, and `config.pingfed.*` placeholders for that
environment before deploying.

## CI/CD (Jenkins)

The root `Jenkinsfile` runs tests, builds and pushes the single image, then
runs `helm upgrade --install` against the environment selected by its
`ENVIRONMENT` build parameter (`dev`/`int`/`uat`/`prod`). See the file's
header comments for the Jenkins credentials it expects (registry login, `oc`
cluster login token) — fill those in for your Jenkins instance before
running it.

## Tests

```bash
pytest
```
