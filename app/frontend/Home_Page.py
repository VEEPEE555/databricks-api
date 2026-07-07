import json

import httpx
import streamlit as st

from app.common.endpoint_registry import ENDPOINTS
from app.frontend.utils.api_client import call_endpoint
from app.frontend.utils.branding import PAGE_ICON, page_header
from app.frontend.utils.form_builder import render_payload_form

st.set_page_config(page_title="Databricks API Console", page_icon=PAGE_ICON, layout="wide")

page_header(
    "Databricks API Console",
    "Pick an endpoint, hand-fill its request payload, and send it against the "
    "backend with a bearer token - a quick way to test any registered "
    "endpoint without leaving the browser.",
)

token = st.text_input(
    "**Bearer token**",
    type="password",
    key="api_token",
    help="Sent as `Authorization: Bearer <token>` on every request from this page.",
)

endpoint_by_label = {e.label: e for e in ENDPOINTS}
selected_label = st.selectbox(
    "**Endpoint**",
    options=list(endpoint_by_label.keys()),
    format_func=lambda label: f"🔹 {endpoint_by_label[label].method}  {label}",
)
endpoint = endpoint_by_label[selected_label]

col1, col2 = st.columns(2)
with col1:
    st.markdown(f"**Path:** `{endpoint.method} {endpoint.path}`")
with col2:
    st.markdown(f"**Proc mapping:** `{endpoint.proc_mapping}`")

st.markdown("**Request payload** — hand-fill the fields below")
generated_payload = render_payload_form(endpoint.request_template, key_prefix=f"form::{endpoint.label}")

st.caption("**Generated JSON:**")
st.json(generated_payload)

if st.button("Send request", type="primary"):
    try:
        response = call_endpoint(endpoint.method, endpoint.path, token, generated_payload)
        st.session_state["last_response"] = {
            "status_code": response.status_code,
            "text": response.text,
        }
    except httpx.HTTPError as exc:
        st.session_state["last_response"] = {"status_code": None, "text": str(exc)}

if "last_response" in st.session_state:
    st.divider()
    resp = st.session_state["last_response"]
    if resp["status_code"] is None:
        st.error(f"Request failed: {resp['text']}")
    else:
        (st.success if resp["status_code"] < 400 else st.error)(f"Status: {resp['status_code']}")
        try:
            st.json(json.loads(resp["text"]))
        except (json.JSONDecodeError, TypeError):
            st.code(resp["text"] or "(empty body)")
