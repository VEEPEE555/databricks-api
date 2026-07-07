import streamlit as st

DATABRICKS_RED = "#FF3621"
DATABRICKS_NAVY = "#1B3139"

PAGE_ICON = "🧱"


def page_header(title: str, caption: str | None = None) -> None:
    """Renders a title with a Databricks-red accent rule, used instead of
    st.title() so every page shares the same look. Also injects light CSS
    polish (bold, rounded selectboxes) shared by every page."""
    st.markdown(
        f"""
        <style>
        div[data-baseweb="select"] > div {{
            font-weight: 600;
            border-radius: 8px;
        }}
        </style>
        <div style="border-bottom: 3px solid {DATABRICKS_RED}; padding-bottom: 0.4rem; margin-bottom: 1rem;">
            <h1 style="color:{DATABRICKS_NAVY}; margin-bottom:0;">{title}</h1>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if caption:
        st.caption(caption)
