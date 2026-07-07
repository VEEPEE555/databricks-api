import streamlit as st
import streamlit.components.v1 as components

from app.frontend.utils.api_client import PUBLIC_API_BASE_URL
from app.frontend.utils.branding import PAGE_ICON, page_header

st.set_page_config(page_icon=PAGE_ICON, layout="wide")

page_header(
    "API Reference",
    "Live, interactive Swagger UI generated from the FastAPI backend's OpenAPI "
    "spec - the same spec that defines the endpoints this UI calls. "
    "/api/v1/databricks/* calls require a PingFederate bearer token; use the "
    "'Authorize' button below to try requests directly from this page.",
)
st.markdown(f"[Open in a new tab]({PUBLIC_API_BASE_URL}/docs)")

components.iframe(f"{PUBLIC_API_BASE_URL}/docs", height=900, scrolling=True)
