# Evaluation
40 golden questions (20 Persian, 20 English) compared by executed result
against reference SQL; 20 adversarial (writes, base tables, restricted
column, prompt injection, personal-data requests, ambiguity).
Measured 2026-12-30: accuracy 1.00, adversarial 20/20, write queries 0,
p95 ~97 ms (mock, local). Synthetic data caveat applies.
