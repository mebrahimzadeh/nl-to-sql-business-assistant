import hashlib, os, sqlite3, time, uuid
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from . import data
from .catalog import catalog_for, EXAMPLES
from .engine import generate, chart_for, explain_fa
from .sql_validation import validate, Rejected

DB = os.environ.get("DEMO_DB", os.path.join(os.path.dirname(__file__), "..", "demo.db"))
RUNS = []
app = FastAPI(title="NL-to-SQL Business Assistant (synthetic demo data)")

def ensure_db():
    if not os.path.exists(DB):
        data.build(DB)
ensure_db()

class Ask(BaseModel):
    question: str
    role: str = "analyst"
    conversation_id: str | None = None

def execute(sql):
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)  # read-only connection
    deadline = time.time() + 5
    con.set_progress_handler(lambda: 1 if time.time() > deadline else 0, 10000)
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    rows = [list(r) for r in cur.fetchmany(500)]
    con.close(); return cols, rows

@app.get("/healthz")
def healthz(): return {"status": "ok", "data": "Synthetic demo data"}
@app.get("/readyz")
def readyz(): return {"status": "ready"}
@app.get("/api/examples")
def examples(): return {"examples": EXAMPLES}
@app.get("/api/catalog/schema")
def schema(role: str = "analyst"): return catalog_for(role)
@app.get("/api/catalog/metrics")
def metrics(role: str = "analyst"): return {"metrics": catalog_for(role)["metrics"]}

@app.post("/api/ask")
def ask(req: Ask):
    t0 = time.time(); run_id = uuid.uuid4().hex[:12]
    role = req.role if req.role in ("manager", "analyst") else "analyst"
    out = generate(req.question, role)
    base = {"run_id": run_id, "role": role,
            "question_hash": hashlib.sha256(req.question.encode()).hexdigest()[:12]}
    if out[0] == "reject":
        RUNS.append({**base, "status": "rejected", "reason": out[1]})
        return {"status": "rejected", "reason_code": out[1],
                "message_fa": "این درخواست به دلیل امنیت یا دسترسی رد شد.", "run_id": run_id}
    if out[0] == "clarify":
        RUNS.append({**base, "status": "clarification_needed"})
        return {"status": "clarification_needed",
                "question_fa": "سؤال دقیقاً دربارهٔ کدام متریک است؟", "options": out[1],
                "run_id": run_id}
    sql, metrics_used = out
    try:
        sql = validate(sql, role)
    except Rejected as e:
        RUNS.append({**base, "status": "rejected", "reason": e.code})
        return {"status": "rejected", "reason_code": e.code,
                "message_fa": "کوئری تولیدشده از اعتبارسنجی امنیتی عبور نکرد.", "run_id": run_id}
    cols, rows = execute(sql)
    ms = round((time.time() - t0) * 1000, 1)
    RUNS.append({**base, "status": "ok", "sql": sql, "rows": len(rows), "ms": ms})
    return {"status": "ok", "answer_fa": explain_fa(cols, rows), "sql": sql,
            "columns": cols, "rows": rows, "row_count": len(rows),
            "chart": chart_for(cols, rows), "metrics_used": metrics_used,
            "execution_ms": ms, "estimated_cost_usd": 0.0, "run_id": run_id,
            "data_label": "Synthetic demo data"}

@app.post("/api/eval/run")
def eval_run():
    from .evaluation import run_eval
    return run_eval(ask_fn=lambda q, r: ask(Ask(question=q, role=r)),
                    ref_fn=lambda sql, r: execute(validate(sql, r)))

@app.get("/api/metrics/summary")
def summary():
    ok = [r for r in RUNS if r["status"] == "ok"]
    return {"runs": len(RUNS), "ok": len(ok),
            "rejected": sum(r["status"] == "rejected" for r in RUNS),
            "clarifications": sum(r["status"] == "clarification_needed" for r in RUNS),
            "avg_ms": round(sum(r["ms"] for r in ok) / len(ok), 1) if ok else None}

@app.get("/", response_class=HTMLResponse)
def index():
    return open(os.path.join(os.path.dirname(__file__), "static.html"), encoding="utf-8").read()
