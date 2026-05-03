"""
Example 2: asyncpg via SQLAlchemy, instrumented only with AsyncPGInstrumentor.

SQLAlchemy's asyncpg dialect routes every parametrised query through asyncpg's
prepared-statement API: it calls Connection.prepare() and then executes the
returned PreparedStatement object.  AsyncPGInstrumentor only patches the raw
Connection-level methods (execute, fetch, fetchrow, fetchval), so it never
sees the queries that travel through PreparedStatement.

Expected result: only BEGIN / COMMIT are visible — the actual CREATE, INSERT,
SELECT, and DROP operations are completely missing from the trace.
"""
import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from opentelemetry.instrumentation.asyncpg import AsyncPGInstrumentor

from otel_setup import configure_tracing, print_span_summary

DSN = "postgresql+asyncpg://mre:mre@localhost:5432/mre"


async def main() -> None:
    exporter = configure_tracing()
    AsyncPGInstrumentor().instrument()

    engine = create_async_engine(DSN, echo=False)

    async with engine.begin() as conn:
        await conn.execute(
            text("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, name TEXT NOT NULL)")
        )
        await conn.execute(text("INSERT INTO users (name) VALUES (:name)"), {"name": "alice"})
        await conn.execute(text("INSERT INTO users (name) VALUES (:name)"), {"name": "bob"})
        result = await conn.execute(text("SELECT id, name FROM users ORDER BY id"))
        rows = result.fetchall()
        print(f"\nRows fetched: {[dict(r._mapping) for r in rows]}")

    async with engine.begin() as conn:
        await conn.execute(text("DROP TABLE IF EXISTS users"))

    await engine.dispose()

    print_span_summary(
        exporter,
        "Example 2 — SQLAlchemy/asyncpg + AsyncPGInstrumentor only\n"
        "  (prepared-statement queries are invisible; only BEGIN/COMMIT appear)",
    )


if __name__ == "__main__":
    asyncio.run(main())
