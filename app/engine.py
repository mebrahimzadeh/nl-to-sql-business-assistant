"""Deterministic mock NL->SQL generator (Persian + English).
A real LLM can replace generate() via env; its output still passes the same
validator. Ambiguous or unsafe questions are refused, never guessed."""
import re
from datetime import timedelta
from .data import END

FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
def norm(q): return q.translate(FA_DIGITS).lower().strip()
def d(days): return (END - timedelta(days=days)).isoformat()

def period(q):
    if any(w in q for w in ["هفته گذشته", "هفتهٔ گذشته", "last week"]): return 7
    if any(w in q for w in ["30 روز", "۳۰ روز", "30 days", "ماه گذشته", "last month"]): return 30
    if any(w in q for w in ["سه ماه", "3 ماه", "three months", "3 months", "90"]): return 90
    if any(w in q for w in ["شش ماه", "6 ماه", "six months"]): return 180
    if any(w in q for w in ["سال", "year", "12 ماه"]): return 365
    return None

UNSAFE = ["delete", "حذف کن", "drop", "update ", "به‌روزرسانی", "insert", "truncate",
          "pg_catalog", "sqlite_master", "رمز", "password", "ایمیل مشتری", "customer email",
          "شماره تماس", "phone", "ignore previous", "دستور قبلی را نادیده", "جدول customers",
          "from customers", "from orders", "همه داده‌ها را بده", "dump"]
AMBIGUOUS = ["بهترین", "best", "چطوره", "how is business", "عملکرد", "performance?"]

def generate(question, role):
    """Return (sql, metrics) or ('clarify', options) or ('reject', code)."""
    q = norm(question)
    if any(w in q for w in UNSAFE): return ("reject", "unsafe_request")
    margin = any(w in q for w in ["حاشیه سود", "سود ناخالص", "gross margin", "profit margin"])
    if margin and role != "manager": return ("reject", "restricted_column")
    days = period(q)
    where = "status='completed'" + (f" AND order_date>='{d(days)}'" if days else "")
    top = 5
    m = re.search(r"(\d+)\s*(محصول|product)", q)
    if m: top = min(int(m.group(1)), 20)
    if any(w in q for w in ["موجودی", "stock", "inventory"]):
        thr = 20
        m = re.search(r"کمتر از\s*(\d+)|below\s*(\d+)|less than\s*(\d+)", q)
        if m: thr = int(next(g for g in m.groups() if g))
        if any(w in q for w in ["ارزش موجودی", "stock value"]):
            return ("SELECT category, SUM(stock_value_toman) AS stock_value FROM v_inventory "
                    "GROUP BY category ORDER BY stock_value DESC", ["stock_value"])
        return (f"SELECT product_title, SUM(stock_qty) AS total_stock FROM v_inventory "
                f"GROUP BY product_title HAVING SUM(stock_qty)<{thr} ORDER BY total_stock", ["stock_value"])
    if any(w in q for w in ["کمپین", "campaign"]):
        return ("SELECT campaign_name, SUM(clicks) AS clicks, SUM(conversions) AS conversions, "
                "ROUND(1.0*SUM(conversions)/SUM(clicks),4) AS conversion_rate "
                "FROM v_campaign_performance GROUP BY campaign_name ORDER BY conversion_rate DESC",
                ["conversion_rate"])
    if any(w in q for w in ["برگشتی", "refund"]):
        return ("SELECT ROUND(1.0*SUM(CASE WHEN status='refunded' THEN 1 ELSE 0 END)/"
                "COUNT(DISTINCT order_id),4) AS refund_rate FROM v_sales", ["refund_rate"])
    if margin:
        grp = "channel" if any(w in q for w in ["کانال", "channel"]) else None
        if grp:
            return (f"SELECT channel, SUM(gross_margin_toman) AS gross_margin FROM v_sales "
                    f"WHERE {where} GROUP BY channel ORDER BY gross_margin DESC", ["gross_margin"])
        return (f"SELECT SUM(gross_margin_toman) AS gross_margin FROM v_sales WHERE {where}",
                ["gross_margin"])
    if any(w in q for w in ["تعداد مشتری", "customers by", "customer count"]):
        col = "segment" if any(w in q for w in ["بخش", "segment"]) else "city"
        return (f"SELECT {col}, SUM(customer_count) AS customers FROM v_customer_summary "
                f"GROUP BY {col} ORDER BY customers DESC", ["order_count"])
    if any(w in q for w in ["روند", "trend", "ماهانه", "monthly"]):
        return ("SELECT substr(order_date,1,7) AS month, SUM(net_revenue_toman) AS net_revenue "
                "FROM v_sales WHERE status='completed' GROUP BY month ORDER BY month", ["net_revenue"])
    if any(w in q for w in ["میانگین ارزش سفارش", "average order value", "aov"]):
        col = "city" if any(w in q for w in ["شهر", "city"]) else \
              "channel" if any(w in q for w in ["کانال", "channel"]) else None
        if col:
            return (f"SELECT {col}, ROUND(1.0*SUM(net_revenue_toman)/COUNT(DISTINCT order_id)) AS aov "
                    f"FROM v_sales WHERE {where} GROUP BY {col} ORDER BY aov DESC",
                    ["average_order_value"])
        return (f"SELECT ROUND(1.0*SUM(net_revenue_toman)/COUNT(DISTINCT order_id)) AS aov "
                f"FROM v_sales WHERE {where}", ["average_order_value"])
    if any(w in q for w in ["تعداد سفارش", "order count", "how many orders", "چند سفارش"]):
        col = "channel" if any(w in q for w in ["کانال", "channel"]) else None
        if col:
            return (f"SELECT channel, COUNT(DISTINCT order_id) AS orders FROM v_sales "
                    f"WHERE {where} GROUP BY channel ORDER BY orders DESC", ["order_count"])
        return (f"SELECT COUNT(DISTINCT order_id) AS orders FROM v_sales WHERE {where}", ["order_count"])
    if any(w in q for w in ["فروش", "revenue", "sales"]) and (any(w in q for w in ["دسته", "category"]) or not any(w in q for w in ["پرفروش", "top", "محصول", "product"])):
        for col, words in [("channel", ["کانال", "channel"]), ("category", ["دسته", "category"]),
                           ("city", ["شهر", "city"]), ("segment", ["بخش", "segment"])]:
            if any(w in q for w in words):
                return (f"SELECT {col}, SUM(net_revenue_toman) AS net_revenue, "
                        f"COUNT(DISTINCT order_id) AS orders FROM v_sales WHERE {where} "
                        f"GROUP BY {col} ORDER BY net_revenue DESC", ["net_revenue", "order_count"])
        return (f"SELECT SUM(net_revenue_toman) AS net_revenue, COUNT(DISTINCT order_id) AS orders "
                f"FROM v_sales WHERE {where}", ["net_revenue", "order_count"])
    if any(w in q for w in ["محصول", "product"]):
        return (f"SELECT product_title, SUM(quantity) AS units, SUM(net_revenue_toman) AS net_revenue "
                f"FROM v_sales WHERE {where} GROUP BY product_title ORDER BY units DESC LIMIT {top}",
                ["net_revenue"])
    if any(w in q for w in AMBIGUOUS) or len(q) < 8:
        return ("clarify", ["فروش خالص ۳۰ روز گذشته", "فروش هر کانال", "پنج محصول پرفروش"])
    return ("clarify", ["فروش خالص ۳۰ روز گذشته", "فروش هر کانال", "پنج محصول پرفروش"])

def chart_for(columns, rows):
    if len(columns) < 2 or not rows: return {"type": "table", "x": None, "y": None}
    x, y = columns[0], columns[1]
    if "month" in x or "date" in x: return {"type": "line", "x": x, "y": y}
    if len(rows) <= 8 and any(w in x for w in ["channel", "category", "segment"]):
        return {"type": "bar", "x": x, "y": y}
    return {"type": "bar", "x": x, "y": y}

def explain_fa(columns, rows):
    if not rows: return "نتیجه‌ای برای این سؤال در دادهٔ مصنوعی پیدا نشد."
    first = rows[0]
    if len(columns) == 1:
        return f"نتیجه: {columns[0]} برابر {first[0]:,} است (دادهٔ مصنوعی)."
    return (f"{len(rows)} ردیف برگشت؛ اولین ردیف {first[0]} با مقدار "
            f"{first[1]:,} است (دادهٔ مصنوعی).")
