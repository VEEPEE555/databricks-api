import json

import streamlit as st


def render_payload_form(template: dict, key_prefix: str) -> dict:
    """Renders one input widget per top-level key in `template` (widget type
    inferred from the template's value type) and returns the current values
    as a dict - the "hand fill a form, get JSON out" testing flow.

    Nested dict/list values fall back to a raw-JSON text area for that field,
    since generating nested form widgets isn't worth the complexity here.
    """
    values: dict = {}
    for field_name, default in template.items():
        widget_key = f"{key_prefix}::{field_name}"
        if isinstance(default, bool):
            values[field_name] = st.checkbox(field_name, value=default, key=widget_key)
        elif isinstance(default, int):
            values[field_name] = st.number_input(field_name, value=default, step=1, key=widget_key)
        elif isinstance(default, float):
            values[field_name] = st.number_input(field_name, value=default, key=widget_key)
        elif isinstance(default, (dict, list)):
            raw = st.text_area(
                f"{field_name} (nested JSON)",
                value=json.dumps(default, indent=2),
                key=widget_key,
                height=100,
            )
            try:
                values[field_name] = json.loads(raw) if raw.strip() else None
            except json.JSONDecodeError:
                st.warning(f"'{field_name}': invalid JSON, sending as raw text instead")
                values[field_name] = raw
        else:
            values[field_name] = st.text_input(
                field_name,
                value="" if default is None else str(default),
                key=widget_key,
            )
    return values
