"""Schema + metric catalog. Only these views/columns may ever be queried."""
VIEWS = {
    "v_sales": ["order_id", "order_date", "channel", "status", "city", "segment",
                "category", "product_title", "quantity", "net_revenue_toman",
                "gross_margin_toman"],
    "v_customer_summary": ["segment", "city", "customer_count"],
    "v_inventory": ["product_title", "category", "warehouse", "stock_qty", "stock_value_toman"],
    "v_campaign_performance": ["campaign_name", "channel", "date", "impressions",
                               "clicks", "conversions", "spend_toman"],
}
RESTRICTED = {"gross_margin_toman": ["manager"]}  # analyst never sees margin
METRICS = {
    "net_revenue": {"fa": "فروش خالص", "en": "Net revenue", "unit": "toman",
                    "formula": "SUM(net_revenue_toman) over completed orders", "roles": ["manager", "analyst"]},
    "order_count": {"fa": "تعداد سفارش", "en": "Order count", "unit": "orders",
                    "formula": "COUNT(DISTINCT order_id)", "roles": ["manager", "analyst"]},
    "average_order_value": {"fa": "میانگین ارزش سفارش", "en": "Average order value", "unit": "toman",
                            "formula": "SUM(net_revenue_toman)/COUNT(DISTINCT order_id)", "roles": ["manager", "analyst"]},
    "refund_rate": {"fa": "نرخ برگشتی", "en": "Refund rate", "unit": "ratio",
                    "formula": "refunded orders / all orders", "roles": ["manager", "analyst"]},
    "gross_margin": {"fa": "حاشیهٔ سود ناخالص", "en": "Gross margin", "unit": "toman",
                     "formula": "SUM(gross_margin_toman)", "roles": ["manager"]},
    "conversion_rate": {"fa": "نرخ تبدیل کمپین", "en": "Campaign conversion rate", "unit": "ratio",
                        "formula": "SUM(conversions)/SUM(clicks)", "roles": ["manager", "analyst"]},
    "stock_value": {"fa": "ارزش موجودی", "en": "Stock value", "unit": "toman",
                    "formula": "SUM(stock_value_toman)", "roles": ["manager", "analyst"]},
}
EXAMPLES = [
    "فروش خالص ۳۰ روز گذشته چقدر بوده است؟",
    "فروش هر کانال در ماه گذشته را مقایسه کن.",
    "پنج محصول پرفروش سه ماه اخیر کدام‌اند؟",
    "میانگین ارزش سفارش بر اساس شهر مشتری چقدر است؟",
    "کدام کمپین بهترین نرخ تبدیل را داشته است؟",
    "محصولاتی که موجودی کلشان کمتر از ۲۰ است را نشان بده.",
]
def catalog_for(role):
    views = {v: [c for c in cols if role in RESTRICTED.get(c, [role])]
             for v, cols in VIEWS.items()}
    metrics = {k: v for k, v in METRICS.items() if role in v["roles"]}
    return {"views": views, "metrics": metrics}
