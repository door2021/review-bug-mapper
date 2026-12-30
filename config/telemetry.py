"""OpenTelemetry setup: traces, metrics and logs, exported over OTLP/HTTP.

Call `configure_telemetry()` once per process, at the entry point:

* web (wsgi.py, asgi.py, `manage.py runserver`)
* Celery worker child processes (see config/celery.py)

Locally the exporters send to the `grafana/otel-lgtm` container from compose.yaml.
It bundles an OpenTelemetry Collector with Tempo (traces), Prometheus (metrics),
Loki (logs) and Grafana to look at them all, on http://localhost:3000.

Exporter settings come from the standard OpenTelemetry environment variables
(`OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_SERVICE_NAME`, ...), so this module only reads
`OTEL_ENABLED` and the deployment environment itself.
"""

import logging
import os

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.celery import CeleryInstrumentor
from opentelemetry.instrumentation.django import DjangoInstrumentor
from opentelemetry.instrumentation.logging.handler import LoggingHandler
from opentelemetry.instrumentation.psycopg import PsycopgInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.logs import set_logger_provider
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_TRUE_VALUES = {"1", "true", "yes", "on"}
_configured = False


def telemetry_enabled() -> bool:
    """True when OTEL_ENABLED is set to a truthy value."""
    return os.environ.get("OTEL_ENABLED", "false").strip().lower() in _TRUE_VALUES


def configure_telemetry(role: str) -> bool:
    """Set up OpenTelemetry for this process. Safe to call more than once.

    Args:
        role: which kind of process this is ("web" or "worker"). It becomes the
            `service.role` resource attribute, so Grafana can tell them apart.

    Returns:
        True if telemetry was configured by this call.
    """
    global _configured
    if _configured or not telemetry_enabled():
        return False

    # A Resource describes *who* produces the telemetry. Every span, metric and
    # log record carries these attributes.
    resource = Resource.create(
        {
            "service.name": os.environ.get("OTEL_SERVICE_NAME", "review-to-bug-mapper"),
            "service.role": role,
            "deployment.environment.name": os.environ.get("APP_ENV", "local"),
        }
    )

    # Traces: spans are buffered and sent in batches by a background thread.
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(tracer_provider)

    # Metrics: a reader collects all instruments and exports every 10 seconds.
    metric_reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(), export_interval_millis=10_000
    )
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[metric_reader]))

    # Logs: standard `logging` records are converted and sent as OTLP logs.
    # Each record carries the active trace and span IDs, which links logs to traces.
    logger_provider = LoggerProvider(resource=resource)
    logger_provider.add_log_record_processor(BatchLogRecordProcessor(OTLPLogExporter()))
    set_logger_provider(logger_provider)
    logging.getLogger().addHandler(
        LoggingHandler(level=logging.INFO, logger_provider=logger_provider)
    )

    # Auto-instrumentation: spans and metrics for every HTTP request, SQL query,
    # Redis command and Celery task, without touching application code.
    DjangoInstrumentor().instrument()
    PsycopgInstrumentor().instrument(enable_commenter=False)
    RedisInstrumentor().instrument()
    CeleryInstrumentor().instrument()  # type: ignore[no-untyped-call]  # package has no hints

    _configured = True
    logging.getLogger(__name__).info("OpenTelemetry configured", extra={"role": role})
    return True
