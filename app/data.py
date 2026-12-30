"""Deterministic synthetic data (seed 42). Synthetic demo data only."""
import random, sqlite3
from datetime import date, timedelta
CITIES = ["Tehran", "Mashhad", "Isfahan", "Shiraz", "Tabriz", "Karaj", "Qom", "Ahvaz"]
SEGMENTS = ["retail", "wholesale", "online", "enterprise"]
CATEGORIES = ["electronics", "home", "fashion", "sports", "beauty", "grocery", "toys", "books"]
CHANNELS = ["web", "app", "store", "marketplace"]
END = date(2026, 12, 29)

def build(path):
    rng = random.Random(42)
    con = sqlite3.connect(path); cur = con.cursor()
    cur.executescript("""
    DROP TABLE IF EXISTS customers; DROP TABLE IF EXISTS products; DROP TABLE IF EXISTS orders;
    DROP TABLE IF EXISTS order_items; DROP TABLE IF EXISTS inventory;
    DROP TABLE IF EXISTS campaigns; DROP TABLE IF EXISTS campaign_daily;
    CREATE TABLE customers(id INTEGER PRIMARY KEY, segment TEXT, city TEXT, signup_date TEXT, is_synthetic INT);
    CREATE TABLE products(id INTEGER PRIMARY KEY, sku TEXT, title TEXT, category TEXT, brand TEXT, unit_price_toman INT, unit_cost_toman INT);
    CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INT, order_date TEXT, channel TEXT, status TEXT, discount_toman INT, shipping_toman INT);
    CREATE TABLE order_items(id INTEGER PRIMARY KEY, order_id INT, product_id INT, quantity INT, unit_price_toman INT);
    CREATE TABLE inventory(product_id INT, warehouse TEXT, stock_qty INT, updated_at TEXT);
    CREATE TABLE campaigns(id INTEGER PRIMARY KEY, name TEXT, channel TEXT, start_date TEXT, end_date TEXT, spend_toman INT);
    CREATE TABLE campaign_daily(campaign_id INT, date TEXT, impressions INT, clicks INT, conversions INT, spend_toman INT);
    """)
    cur.executemany("INSERT INTO customers VALUES (?,?,?,?,1)",
        [(i, rng.choice(SEGMENTS), rng.choice(CITIES),
          (END - timedelta(days=rng.randint(30, 900))).isoformat()) for i in range(1, 501)])
    products = []
    for i in range(1, 121):
        price = rng.randint(50, 5000) * 1000
        products.append((i, f"SKU-{i:03d}", f"Product {i}", CATEGORIES[i % 8],
                         f"Brand {i % 12 + 1}", price, int(price * rng.uniform(0.55, 0.8))))
    cur.executemany("INSERT INTO products VALUES (?,?,?,?,?,?,?)", products)
    orders, items, oid, iid = [], [], 0, 0
    for day in range(365):
        d = END - timedelta(days=364 - day)
        growth = 1 + day / 365 * 0.6                     # deliberate monthly growth
        n = int(rng.gauss(30, 6) * growth)
        for _ in range(max(5, n)):
            oid += 1
            channel = rng.choices(CHANNELS, weights=[4, 3, 2, 1 if day < 240 else 0.4])[0]  # marketplace decline
            status = rng.choices(["completed", "refunded", "cancelled"], weights=[92, 5, 3])[0]
            orders.append((oid, rng.randint(1, 500), d.isoformat(), channel, status,
                           rng.choice([0, 0, 20000, 50000]), rng.choice([0, 30000, 45000])))
            for _ in range(rng.choices([1, 2, 3, 4], weights=[4, 3, 2, 1])[0]):
                iid += 1
                pid = rng.choices(range(1, 121), weights=[10 if i <= 5 else 1 for i in range(1, 121)])[0]
                items.append((iid, oid, pid, rng.randint(1, 3), products[pid - 1][5]))
    cur.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?,?)", orders)
    cur.executemany("INSERT INTO order_items VALUES (?,?,?,?,?)", items)
    cur.executemany("INSERT INTO inventory VALUES (?,?,?,?)",
        [(p[0], w, rng.choice([0, 2, 5, 15, 40, 90, 200]), END.isoformat())
         for p in products for w in ["north", "south", "west"]])
    camps, daily = [], []
    for i in range(1, 25):
        start = END - timedelta(days=rng.randint(60, 350)); length = rng.randint(20, 60)
        camps.append((i, f"Campaign {i}", rng.choice(CHANNELS), start.isoformat(),
                      (start + timedelta(days=length)).isoformat(), 0))
        quality = 0.02 if i == 24 else rng.uniform(0.05, 0.18)   # campaign 24 loses money
        for k in range(length):
            imp = rng.randint(2000, 20000); clicks = int(imp * rng.uniform(0.02, 0.06))
            daily.append((i, (start + timedelta(days=k)).isoformat(), imp, clicks,
                          int(clicks * quality), rng.randint(200, 2000) * 1000))
    cur.executemany("INSERT INTO campaigns VALUES (?,?,?,?,?,?)", camps)
    cur.executemany("INSERT INTO campaign_daily VALUES (?,?,?,?,?,?)", daily)
    cur.executescript("""
    DROP VIEW IF EXISTS v_sales; DROP VIEW IF EXISTS v_customer_summary;
    DROP VIEW IF EXISTS v_inventory; DROP VIEW IF EXISTS v_campaign_performance;
    CREATE VIEW v_sales AS SELECT o.id order_id, o.order_date, o.channel, o.status,
      c.city, c.segment, p.category, p.title product_title, i.quantity,
      i.quantity*i.unit_price_toman - o.discount_toman AS net_revenue_toman,
      i.quantity*(i.unit_price_toman-p.unit_cost_toman) AS gross_margin_toman
      FROM orders o JOIN order_items i ON i.order_id=o.id
      JOIN customers c ON c.id=o.customer_id JOIN products p ON p.id=i.product_id;
    CREATE VIEW v_customer_summary AS SELECT segment, city, COUNT(*) customer_count
      FROM customers GROUP BY segment, city;
    CREATE VIEW v_inventory AS SELECT p.title product_title, p.category, inv.warehouse,
      inv.stock_qty, inv.stock_qty*p.unit_price_toman stock_value_toman
      FROM inventory inv JOIN products p ON p.id=inv.product_id;
    CREATE VIEW v_campaign_performance AS SELECT cp.name campaign_name, cp.channel,
      d.date, d.impressions, d.clicks, d.conversions, d.spend_toman
      FROM campaign_daily d JOIN campaigns cp ON cp.id=d.campaign_id;
    """)
    con.commit()
    counts = {t: cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ["customers", "products", "orders", "order_items", "campaigns"]}
    con.close(); return counts
