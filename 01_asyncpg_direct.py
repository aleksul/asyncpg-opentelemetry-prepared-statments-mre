"""
Example 1: asyncpg with direct (non-prepared) queries.

Every query goes through asyncpg's execute() path, which the OTel
instrumentation wraps. You should see a span for each query.
"""
import asyncio
import asyncpg
from opentelemetry.instrumentation.asyncpg import AsyncPGInstrumentor

from otel_setup import configure_tracing, print_span_summary

DSN = "postgresql://mre:mre@localhost:5432/mre"


async def main() -> None:
    exporter = configure_tracing()
    AsyncPGInstrumentor().instrument()

    conn = await asyncpg.connect(DSN)
    try:
        await conn.execute(
            "CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, name TEXT NOT NULL)"
        )
        await conn.execute("INSERT INTO users (name) VALUES ($1)", "alice")
        await conn.execute("INSERT INTO users (name) VALUES ($1)", "bob")
        rows = await conn.fetch("SELECT id, name FROM users ORDER BY id")
        print(f"\nRows fetched: {[dict(r) for r in rows]}")
    finally:
        await conn.execute("DROP TABLE IF EXISTS users")
        await conn.close()

    print_span_summary(exporter, "Example 1 — asyncpg direct queries")


if __name__ == "__main__":
    asyncio.run(main())
