# Single image, single pod, single container running both services:
# uvicorn (FastAPI backend, port 8000) and Streamlit (UI, port 8501), started
# together by entrypoint.sh. Build context is the repository root:
#   docker build -t mco-databricks-api .
FROM python:3.11-slim

WORKDIR /app

COPY requirements/backend.txt requirements/frontend.txt /app/requirements/
RUN pip install --no-cache-dir \
    -r /app/requirements/backend.txt \
    -r /app/requirements/frontend.txt

COPY app /app/app
COPY .streamlit /app/.streamlit
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# OpenShift runs containers as an arbitrary, non-root UID in the root (0) group.
# Make the working directory writable by that group instead of assuming a fixed UID.
RUN chgrp -R 0 /app && chmod -R g=u /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

EXPOSE 8000 8501

ENTRYPOINT ["/app/entrypoint.sh"]
