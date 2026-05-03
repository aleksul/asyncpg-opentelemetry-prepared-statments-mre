"""Shared OpenTelemetry setup: console exporter that prints every span."""
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.export import ConsoleSpanExporter


def configure_tracing() -> InMemorySpanExporter:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    return exporter


def print_span_summary(exporter: InMemorySpanExporter, label: str) -> None:
    spans = exporter.get_finished_spans()
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"  Total spans recorded: {len(spans)}")
    print(f"{'='*60}")
    for span in spans:
        db_statement = span.attributes.get("db.statement", "<none>")
        print(f"  [{span.name}]  db.statement={db_statement!r}")
    print()
