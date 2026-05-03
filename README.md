# asyncpg × OpenTelemetry — prepared-statement instrumentation gap (MRE)

This repo is a minimal reproducible example showing that
`opentelemetry-instrumentation-asyncpg` does **not** instrument queries that
travel through asyncpg's prepared-statement API
(`Connection.prepare()` → `PreparedStatement`).

## The problem

`AsyncPGInstrumentor` patches `Connection.execute()`, `Connection.fetch()`,
`Connection.fetchrow()`, and `Connection.fetchval()`. Any query that is
executed via a `PreparedStatement` object bypasses those patches entirely —
no span is emitted.

This silently swallows traces in two common situations:

| Scenario | What you lose |
|---|---|
| SQLAlchemy with the `asyncpg` dialect | All parametrised queries — SQLAlchemy calls `prepare()` internally for every statement |
| Direct use of `conn.prepare()` | All statements executed through the returned `PreparedStatement` |

## Setup

**Requirements:** Python 3.12+, [uv](https://docs.astral.sh/uv/), Docker

```bash
# Start PostgreSQL
docker compose up -d

# Install dependencies
uv sync
```

## Examples

### Example 1 — asyncpg direct queries ✅

All queries go through `Connection.execute()` / `Connection.fetch()`, which
are patched by the instrumentation. Every statement produces a span.

```bash
uv run python 01_asyncpg_direct.py
```

**Expected output summary:**

```
Total spans recorded: 5
  [CREATE]  db.statement='CREATE TABLE IF NOT EXISTS users ...'
  [INSERT]  db.statement='INSERT INTO users (name) VALUES ($1)'
  [INSERT]  db.statement='INSERT INTO users (name) VALUES ($1)'
  [SELECT]  db.statement='SELECT id, name FROM users ORDER BY id'
  [DROP]    db.statement='DROP TABLE IF EXISTS users'
```

---

### Example 2 — SQLAlchemy with asyncpg dialect ❌

SQLAlchemy's asyncpg dialect calls `Connection.prepare()` for every
parametrised query, then executes the resulting `PreparedStatement`.
`AsyncPGInstrumentor` never sees those calls.

Only `BEGIN` / `COMMIT` (which SQLAlchemy issues via un-prepared
`Connection.execute()`) are visible. The actual SQL is invisible.

```bash
uv run python 02_sqlalchemy_asyncpg.py
```

**Expected output summary:**

```
Total spans recorded: 6
  [BEGIN;]    db.statement='BEGIN;'
  [ROLLBACK;] db.statement='ROLLBACK;'   ← pool probe
  [BEGIN;]    db.statement='BEGIN;'
  [COMMIT;]   db.statement='COMMIT;'
  [BEGIN;]    db.statement='BEGIN;'
  [COMMIT;]   db.statement='COMMIT;'
```

No CREATE, INSERT, SELECT, or DROP spans appear.

---

### Example 3 — explicit `conn.prepare()` ❌

Directly calling `conn.prepare()` and executing through the returned
`PreparedStatement` object. Only the two statements that use plain
`conn.execute()` (CREATE TABLE, DROP TABLE) produce spans.

```bash
uv run python 03_asyncpg_prepared_statements.py
```

**Expected output summary:**

```
Total spans recorded: 2
  [CREATE]  db.statement='CREATE TABLE IF NOT EXISTS users ...'
  [DROP]    db.statement='DROP TABLE IF EXISTS users'
```

INSERT (via `executemany`) and SELECT (via `fetch`) on the prepared
statement produce no spans at all.

---

## Teardown

```bash
docker compose down -v
```

## Versions

See `uv.lock` for exact pinned versions. The issue
reproduces with `opentelemetry-instrumentation-asyncpg` 0.62b1 and
`asyncpg` 0.31.x.
