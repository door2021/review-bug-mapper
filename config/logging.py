"""Logging helpers shared by all settings modules."""

import logging

from opentelemetry import trace


class TraceContextFilter(logging.Filter):
    """Add the current trace and span IDs to every log record.

    The console format prints them, so a line in the terminal can be looked up in
    Grafana (Tempo) by its trace ID. Outside a span, the IDs are all zeros.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        context = trace.get_current_span().get_span_context()
        record.trace_id = format(context.trace_id, "032x")
        record.span_id = format(context.span_id, "016x")
        return True  # never drop the record; we only add fields
