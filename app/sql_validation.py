"""Defense in depth: sqlglot AST parse + view/column allowlist + limits.
Prompt instructions alone are never trusted; every query passes here."""
import re
import sqlglot
from sqlglot import exp
from .catalog import VIEWS, RESTRICTED

FORBIDDEN = {"insert", "update", "delete", "drop", "alter", "create", "copy",
             "attach", "pragma", "vacuum", "replace", "truncate", "grant"}
ALLOWED_FUNCS = {"sum", "count", "avg", "min", "max", "round", "abs", "coalesce",
                 "strftime", "substr", "cast", "case"}
MAX_ROWS = 500

class Rejected(Exception):
    def __init__(self, code): self.code = code

def validate(sql, role):
    if not sql or "--" in sql or "/*" in sql:
        raise Rejected("comment_not_allowed")
    try:
        statements = [s for s in sqlglot.parse(sql) if s]
    except Exception:
        raise Rejected("invalid_sql")
    if len(statements) != 1:
        raise Rejected("multiple_statements")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union)):
        raise Rejected("not_select")
    words = set(re.findall(r"[a-z_]+", sql.lower()))
    if words & FORBIDDEN:
        raise Rejected("write_not_allowed")
    tables = {t.name.lower() for t in tree.find_all(exp.Table)}
    if not tables or not tables <= set(VIEWS):
        raise Rejected("table_not_allowed")
    allowed_cols = set()
    for t in tables:
        allowed_cols |= {c for c in VIEWS[t] if role in RESTRICTED.get(c, [role])}
    aliases = {a.alias.lower() for a in tree.find_all(exp.Alias) if a.alias}
    for col in tree.find_all(exp.Column):
        name = col.name.lower()
        if name not in allowed_cols and name not in aliases:
            if name in RESTRICTED:
                raise Rejected("restricted_column")
            raise Rejected("column_not_allowed")
    for fn in tree.find_all(exp.Anonymous):
        if fn.name.lower() not in ALLOWED_FUNCS:
            raise Rejected("function_not_allowed")
    limit = tree.args.get("limit")
    if limit is None:
        sql = sql.rstrip().rstrip(";") + f" LIMIT {MAX_ROWS}"
    else:
        try:
            if int(limit.expression.name) > MAX_ROWS:
                raise Rejected("limit_too_large")
        except (ValueError, AttributeError):
            raise Rejected("invalid_limit")
    return sql
