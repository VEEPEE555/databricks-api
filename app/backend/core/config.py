from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "mco-databricks-api"
    log_level: str = "INFO"

    # Azure Databricks workspace URL, e.g. https://adb-1234567890123456.7.azuredatabricks.net
    databricks_host: str

    # Azure AD resource ID for Azure Databricks (first-party app, fixed value)
    databricks_aad_resource_id: str = "2ff814a6-3304-4ab8-85cb-cd0e6f879c1d"

    # Optional default SQL warehouse used when a request omits one
    default_sql_warehouse_id: str | None = None

    # Timeout applied to outbound Databricks SDK calls
    request_timeout_seconds: int = 300

    # --- Inbound auth: PingFederate-issued OAuth2/OIDC bearer tokens ---
    # JWKS endpoint PingFederate publishes its signing keys at, e.g.
    # https://pingfed.example.com/pf/JWKS
    pingfed_jwks_url: str = ""
    # Expected `iss` claim, e.g. https://pingfed.example.com
    pingfed_issuer: str = ""
    # Expected `aud` claim - the identifier PingFederate issued this API as the audience for
    pingfed_audience: str = ""
    # Optional: reject tokens that don't carry this scope in their `scope` claim
    pingfed_required_scope: str | None = None
    # How long fetched JWKS signing keys are cached before being re-fetched
    pingfed_jwks_cache_seconds: int = 300


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
