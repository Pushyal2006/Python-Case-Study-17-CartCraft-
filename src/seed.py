import random
from datetime import datetime, timedelta
from faker import Faker
from src.db import DatabaseManager

fake = Faker("en_IN")


def seed_database():
    db = DatabaseManager()
    db.init_db()
    categories = ["Electronics", "Fashion", "Home", "Books", "Beauty"]

    with db.get_connection() as conn:
        cur = conn.cursor()

        for i in range(1, 101):
            price = round(random.uniform(200, 5000), 2)
            cur.execute(
                "INSERT OR IGNORE INTO products (sku, name, category, price) VALUES (?, ?, ?, ?)",
                (f"SKU-{i:04d}", f"Product {i}", random.choice(categories), price)
            )
            cur.execute(
                "INSERT OR IGNORE INTO inventory (product_id, stock_qty) VALUES (?, ?)",
                (i, random.randint(50, 500))
            )

        for i in range(1, 201):
            cur.execute(
                "INSERT OR IGNORE INTO customers (name, email, city) VALUES (?, ?, ?)",
                (fake.name(), f"user{i}@example.com", "Mumbai")
            )

        coupons = [
            ("FESTIVE20", 20.0, "2026-12-31", 500, 0),
            ("MUMBAI10", 10.0, "2026-12-31", 500, 0),
            ("OLD50", 50.0, "2025-01-01", 100, 10),
            ("MAXED25", 25.0, "2026-12-31", 5, 5),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO coupons (code, discount_pct, expiry_date, max_uses, times_used)"
            " VALUES (?, ?, ?, ?, ?)",
            coupons
        )

        start = datetime(2026, 1, 1)
        for _ in range(1000):
            cid = random.randint(1, 200)
            pid = random.randint(1, 100)
            qty = random.randint(1, 3)
            price = cur.execute(
                "SELECT price FROM products WHERE product_id = ?", (pid,)
            ).fetchone()["price"]
            gross = round(price * qty, 2)

            coupon_id = random.choice([None, None, 1, 2])
            discount = 0.0
            if coupon_id:
                pct = cur.execute(
                    "SELECT discount_pct FROM coupons WHERE coupon_id = ?", (coupon_id,)
                ).fetchone()["discount_pct"]
                discount = round(gross * (pct / 100), 2)

            net = round(gross - discount, 2)
            o_date = (start + timedelta(days=random.randint(0, 340))).strftime("%Y-%m-%d")

            cur.execute(
                "INSERT INTO orders (customer_id, product_id, coupon_id, quantity, "
                "gross_amount, discount_amount, net_amount, order_date) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (cid, pid, coupon_id, qty, gross, discount, net, o_date)
            )
        conn.commit()
    print("Done! Seeded 1,000+ rows.")


if __name__ == "__main__":
    seed_database()