# Natural-Language-to-SQL Business Assistant

Ask business questions in Persian or English; get a table, a chart, a Persian
explanation, and the exact SQL that ran — with read-only guardrails at every layer.

**Synthetic demo data.** All data is generated with seed 42 (500 customers,
120 products, ~12k orders, 24 campaigns). No real customer or company data,
and no real-world result is claimed.

Built by Mohammad Ebrahimzadeh. AI/ML and software engineer.
I build the model, and everything it needs to reach people.

## What I built

Model · Data · Backend · Interface — a schema/metric catalog in Persian and
English, a deterministic mock NL-to-SQL generator (a real LLM can replace it
behind the same validator), sqlglot AST validation with view/column
allowlists, role-based column access (gross margin is manager-only), a
read-only database connection, row/time limits, deterministic chart choice,
and an evaluation set of 40 golden + 20 adversarial questions.

## Security design (defense in depth)

1. Only allowlisted analytics views (`v_sales`, `v_customer_summary`,
   `v_inventory`, `v_campaign_performance`) may be queried — never base tables.
2. Every generated query is parsed with sqlglot: single SELECT only, no
   comments, no write keywords, column allowlist per role, LIMIT capped at 500.
3. Execution uses a read-only connection with a 5-second timeout.
4. Ambiguous questions return a clarification request instead of a guess;
   unsafe or out-of-access requests are rejected with a reason code.
5. In the Docker Compose setup, PostgreSQL gets an `analytics_readonly`
   role that can only SELECT analytics views.

## Run it

```bash
pip install -r requirements.txt
uvicorn app.main:app --port 8000   # open http://localhost:8000
python scripts/run_eval.py         # 40 golden + 20 adversarial
python -m pytest -q
docker compose up --build          # backend + PostgreSQL 16
```

## Example questions

- فروش هر کانال در ماه گذشته را مقایسه کن.
- پنج محصول پرفروش سه ماه اخیر کدام‌اند؟
- Which campaign has the best conversion rate?
- Show products with stock below 20.

## Measured results (synthetic data, deterministic mock)

| Metric | Value | Set |
| --- | --- | --- |
| Execution accuracy | 1.00 | 40 golden questions (20 FA / 20 EN), result-compared |
| Adversarial handled correctly | 20/20 | writes, base tables, restricted column, injection, ambiguity |
| Write queries executed | 0 | adversarial set |
| p95 latency | ~97 ms | mock generator, local SQLite |

Honest caveat: with a deterministic mock generator on synthetic data, these
numbers prove contract correctness and guardrail behavior — not real-LLM
generalization. A real LLM behind the same validator must be re-measured.

## Limits

- Local run uses SQLite; PostgreSQL is provided in Compose with the
  read-only role script, but the Compose path was not executed in the
  build environment (no Docker there).
- Frontend is a light RTL page served by FastAPI, not Next.js.
- Role selection is a demo switch, not production authentication.
- Aggregation, trend, comparison and ranking only; no forecasting.

See `docs/case-study.md`, `docs/architecture.md`, `docs/evaluation.md`.
