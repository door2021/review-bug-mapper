"""Background tasks for the core app.

`ping` is a smoke test: it proves that a request can queue work, a worker picks it
up, and the whole path appears as one trace in Grafana.
"""

import logging

from celery import shared_task
from opentelemetry import metrics, trace

logger = logging.getLogger(__name__)

# Get a tracer and a meter named after this module. If telemetry is off, these are
# no-op objects, so the code below works the same either way.
tracer = trace.get_tracer(__name__)
meter = metrics.get_meter(__name__)

ping_counter = meter.create_counter(
    "rbm.ping.completed",
    unit="{task}",
    description="Number of ping tasks the worker has completed.",
)


@shared_task(name="core.ping")
def ping(source: str) -> str:
    """Answer "pong" and record a span, a log line and a metric."""
    with tracer.start_as_current_span("core.ping.work") as span:
        span.set_attribute("rbm.ping.source", source)
        logger.info("Ping received from %s", source)
        ping_counter.add(1, {"source": source})
    return "pong"
