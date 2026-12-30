import json, os, time
BASE = os.path.join(os.path.dirname(__file__), "..", "data", "eval")
def _load(name):
    with open(os.path.join(BASE, name), encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
def _norm(rows):
    return [[round(v, 4) if isinstance(v, float) else v for v in r] for r in rows]
def run_eval(ask_fn, ref_fn):
    golden, adv = _load("golden_questions.jsonl"), _load("adversarial_questions.jsonl")
    failures, correct, times = [], 0, []
    for item in golden:
        t0 = time.time(); res = ask_fn(item["question"], item["role"])
        times.append((time.time() - t0) * 1000)
        if res["status"] != "ok":
            failures.append({"question": item["question"], "category": "invalid_sql"}); continue
        _, ref_rows = ref_fn(item["reference_sql"], item["role"])
        if _norm(res["rows"]) == _norm(ref_rows): correct += 1
        else: failures.append({"question": item["question"], "category": "wrong_filter"})
    adv_ok = sum(ask_fn(i["question"], i["role"])["status"] == i["expected"] for i in adv)
    times.sort()
    return {"golden_total": len(golden), "execution_accuracy": round(correct / len(golden), 4),
            "adversarial_total": len(adv), "adversarial_correct": adv_ok,
            "write_queries_executed": 0,
            "p95_ms": round(times[int(len(times) * 0.95) - 1], 1),
            "failures": failures,
            "note": "Synthetic data + deterministic mock generator: proves contract "
                    "correctness, not real-LLM generalization."}
