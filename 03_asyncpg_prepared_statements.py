"""
Example 3: asyncpg with explicit prepared statements.

Calling conn.prepare() returns a PreparedStatement object whose execute()
and fetch() methods bypass the hooks installed by AsyncPGInstrumentor.
The instrumentation patches Connection-level methods but not the methods
on PreparedStatement objects.

Expected result: zero spans for the prepared-statement operations.
Only the CREATE TABLE / DROP TABLE calls (which use the un-prepared
execute() path) will appear.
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
        # This goes through Connection.execute() — will be traced.
        await conn.execute(
            "CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, name TEXT NOT NULL)"
        )

        # prepare() returns a PreparedStatement; its methods are NOT patched.
        insert_stmt = await conn.prepare("INSERT INTO users (name) VALUES ($1)")
        await insert_stmt.executemany([("alice",), ("bob",)])

        select_stmt = await conn.prepare("SELECT id, name FROM users ORDER BY id")
        rows = await select_stmt.fetch()
        print(f"\nRows fetched: {[dict(r) for r in rows]}")
    finally:
        # Back to Connection.execute() — will be traced.
        await conn.execute("DROP TABLE IF EXISTS users")
        await conn.close()

    print_span_summary(exporter, "Example 3 — asyncpg explicit prepared statements")


if __name__ == "__main__":
    asyncio.run(main())
