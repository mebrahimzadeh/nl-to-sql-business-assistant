# Architecture
Question (FA/EN) -> catalog context by role -> SQL generation (mock or LLM)
-> sqlglot AST validation + allowlists + LIMIT -> read-only execution
(5s timeout, 500 rows) -> chart spec + Persian explanation from rows only
-> run log (hash, SQL, status, ms, rows). Synthetic demo data throughout.
