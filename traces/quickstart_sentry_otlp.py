"""GL Observability Library - Quickstart Example

This script demonstrates how to initialize the GL Observability library to send
traces to Sentry over OTLP on a FastAPI application. Spans are sent to the OTLP
endpoint of the Sentry project, while errors are sent to its Issues.

Each endpoint generates the following trace:

    GET /<endpoint>
    ├── parent-1
    │   ├── child-1.1
    │   ├── child-1.2
    │   └── child-1.3
    └── parent-2
        ├── child-2.1
        ├── child-2.2
        └── child-2.3   <- the /error endpoint raises here

required environment variables:
- SENTRY_DSN: The Sentry DSN
- PROJECT_NAME: The name of the project
- ENVIRONMENT: The environment (e.g., staging, production)
- RELEASE: The release version
"""

import os
import time

from dotenv import load_dotenv
from fastapi import FastAPI
from gl_observability import (
    init_telemetry,
    TelemetryConfig,
    SentryOTLPBackendConfig,
    FastAPIConfig,
)
from opentelemetry import trace

load_dotenv()

config = {
    "sentry_dsn": os.getenv("SENTRY_DSN", ""),
    "project_name": os.getenv("PROJECT_NAME"),
    "environment": os.getenv("ENVIRONMENT"),
    "release": os.getenv("RELEASE"),
}

app = FastAPI()
fastapi_config = FastAPIConfig(app=app)

backend_config = SentryOTLPBackendConfig(dsn=config["sentry_dsn"])

otel_config = TelemetryConfig(
    attributes={
        "service.name": config["project_name"],
        "service.version": config["release"],  ## Used as the Sentry release.
        "deployment.environment.name": config["environment"],  ## Required, used as the Sentry environment.
    },
    backend_config=backend_config,
    fastapi_config=fastapi_config,
    log_trace_context=True, ## Enable this to connect log data with trace data.
)
init_telemetry(otel_config)

tracer = trace.get_tracer(__name__)

# ====================================================================
# Below are example endpoints that generate traces
# You can add more endpoints as needed
# ====================================================================

PARENT_COUNT = 2
CHILD_COUNT = 3

def create_nested_spans(raise_on_last_span: bool = False) -> None:
    """Create 2 spans under the current span, each with 3 child spans.

    Args:
        raise_on_last_span (bool, optional): Whether to raise an error inside the last child span.
            Defaults to False.

    Raises:
        RuntimeError: If raise_on_last_span is True.
    """
    for parent in range(1, PARENT_COUNT + 1):
        with tracer.start_as_current_span(f"parent-{parent}"):
            for child in range(1, CHILD_COUNT + 1):
                with tracer.start_as_current_span(f"child-{parent}.{child}"):
                    time.sleep(0.05)  # Simulate work so the span has a visible duration.
                    if raise_on_last_span and parent == PARENT_COUNT and child == CHILD_COUNT:
                        raise RuntimeError("This is an error message from the last span")

@app.get("/hello-world")
def hello_world():
    """Hello World endpoint that generates a trace with nested spans."""
    create_nested_spans()
    return {"message": "Hello World"}

@app.get("/error")
def error():
    """Error endpoint that generates a trace with nested spans and raises in the last span."""
    create_nested_spans(raise_on_last_span=True)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
