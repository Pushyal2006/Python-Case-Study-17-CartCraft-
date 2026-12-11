from datetime import date
from src.db import DatabaseManager
from src.exceptions import (
    CouponExpiredError,
    CouponUsageLimitError,
    InsufficientStockError,
)


class CartCraftApp:
    def __init__(self, db=None):
        self.db = db or DatabaseManager()

    def validate_coupon(self, conn, code):
        row = conn.execute(
            "SELECT * FROM coupons WHERE code = ?", (code,)
        ).fetchone()
        if not row:
            raise ValueError(f"Coupon '{code}' not found.")
        if row["expiry_date"] < date.today().isoformat():
            raise CouponExpiredError(f"Coupon '{code}' is expired.")
        if row["times_used"] >= row["max_uses"]:
            raise CouponUsageLimitError(f"Coupon '{code}' reached its limit.")
        return row

    def place_order(self, cid, pid, qty, code=None):
        conn = self.db.get_connection()
        try:
            inv = conn.execute(
                "SELECT stock_qty FROM inventory WHERE product_id = ?", (pid,)
            ).fetchone()
            if not inv or inv["stock_qty"] < qty:
                raise InsufficientStockError("Not enough stock.")

            price = conn.execute(
                "SELECT price FROM products WHERE product_id = ?", (pid,)
            ).fetchone()["price"]
            gross = round(price * qty, 2)
            discount, coupon_id = 0.0, None

            if code:
                c = self.validate_coupon(conn, code)
                coupon_id = c["coupon_id"]
                discount = round(gross * (c["discount_pct"] / 100), 2)
                conn.execute(
                    "UPDATE coupons SET times_used = times_used + 1 "
                    "WHERE coupon_id = ?", (coupon_id,)
                )

            net = round(gross - discount, 2)
            conn.execute(
                "UPDATE inventory SET stock_qty = stock_qty - ? "
                "WHERE product_id = ?", (qty, pid)
            )
            conn.execute(
                "INSERT INTO orders (customer_id, product_id, coupon_id, "
                "quantity, gross_amount, discount_amount, net_amount, "
                "order_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (cid, pid, coupon_id, qty, gross, discount, net,
                 date.today().isoformat())
            )
            conn.commit()
            print(f"Order placed! Net total: Rs. {net}")
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def menu(self):
        while True:
            print("\n1. View Products  2. Add Product  3. Place Order  "
                  "4. Update Stock  5. Delete Product  6. Exit")
            ch = input("Choice: ").strip()
            try:
                if ch == "1":
                    with self.db.get_connection() as conn:
                        rows = conn.execute(
                            "SELECT p.product_id, p.name, p.price, i.stock_qty "
                            "FROM products p LEFT JOIN inventory i "
                            "ON p.product_id = i.product_id LIMIT 5"
                        ).fetchall()
                        for r in rows:
                            print(dict(r))
                elif ch == "2":
                    sku = input("SKU: ")
                    name = input("Name: ")
                    cat = input("Category: ")
                    price = float(input("Price: "))
                    with self.db.get_connection() as conn:
                        cur = conn.execute(
                            "INSERT INTO products (sku, name, category, price) "
                            "VALUES (?, ?, ?, ?)", (sku, name, cat, price)
                        )
                        conn.execute(
                            "INSERT INTO inventory (product_id, stock_qty) "
                            "VALUES (?, 100)", (cur.lastrowid,)
                        )
                        conn.commit()
                    print("Added.")
                elif ch == "3":
                    cid = int(input("Customer ID (1-200): "))
                    pid = int(input("Product ID (1-100): "))
                    qty = int(input("Quantity: "))
                    code = input("Coupon (blank for none): ").strip() or None
                    self.place_order(cid, pid, qty, code)
                elif ch == "4":
                    pid = int(input("Product ID: "))
                    qty = int(input("New Stock: "))
                    with self.db.get_connection() as conn:
                        conn.execute(
                            "UPDATE inventory SET stock_qty = ? "
                            "WHERE product_id = ?", (qty, pid)
                        )
                        conn.commit()
                    print("Updated.")
                elif ch == "5":
                    pid = int(input("Product ID: "))
                    with self.db.get_connection() as conn:
                        conn.execute(
                            "DELETE FROM products WHERE product_id = ?", (pid,)
                        )
                        conn.commit()
                    print("Deleted.")
                elif ch == "6":
                    break
            except Exception as exc:
                print(f"Error: {exc}")


if __name__ == "__main__":
    CartCraftApp().menu()