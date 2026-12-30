# Case study — NL-to-SQL business assistant

## Problem
Managers ask questions in Persian or English and need numbers, tables and
charts without writing SQL — while the system must never run a destructive
query, leak restricted columns, or invent figures.

## What was built
Schema/metric catalog (FA/EN), NL-to-SQL generation, sqlglot AST validation
with view/column allowlists, role-based access, read-only execution with
row/time limits, deterministic charts, Persian explanations grounded only in
returned rows, and a 40+20 evaluation set.

## Tools / stack
Python 3.12, FastAPI, sqlglot, SQLite locally, PostgreSQL 16 in Compose,
pytest, Docker Compose, GitHub Actions CI.

## My role
Designed and built the whole path: data model, synthetic seed, catalog,
generator, validator, API, UI, evaluation and docs. — Mohammad Ebrahimzadeh

## Result / metrics
Synthetic demo data, deterministic mock: execution accuracy 1.00 on 40
golden questions, 20/20 adversarial handled correctly, 0 write queries
executed, p95 ~97 ms. Contract correctness only; not a real-LLM claim.

## Security design
Allowlisted views, AST validation, per-role column allowlist, read-only
connection, LIMIT cap, timeout, clarification instead of guessing.

## Failure cases
Ambiguous questions clarify; margin for analyst is rejected; injection and
base-table access are rejected; unsupported phrasing clarifies rather than
guessing a metric.
