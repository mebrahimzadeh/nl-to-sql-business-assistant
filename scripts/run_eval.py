import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.main import ask, Ask, execute
from app.evaluation import run_eval
from app.sql_validation import validate
print(json.dumps(run_eval(lambda q, r: ask(Ask(question=q, role=r)),
                           lambda s, r: execute(validate(s, r))), ensure_ascii=False, indent=2))
