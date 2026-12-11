import pytest
from src.db import DatabaseManager
from src.app import CartCraftApp
from src.exceptions import CouponExpiredError, CouponUsageLimitError


@pytest.fixture
def app():
    db = DatabaseManager(":memory:")
    conn = db.get_connection()
    db.get_connection = lambda: conn
    db.init_db("schema.sql")

    conn.execute(
        "INSERT INTO products (sku, name, category, price) "
        "VALUES ('T1', 'Mouse', 'Tech', 1000)"
    )
    conn.execute("INSERT INTO inventory (product_id, stock_qty) VALUES (1, 10)")
    conn.execute(
        "INSERT INTO customers (name, email) VALUES ('Amit', 'amit@test.com')"
    )
    conn.execute(
        "INSERT INTO coupons (code, discount_pct, expiry_date, max_uses, times_used) "
        "VALUES ('OLD', 10, '2020-01-01', 10, 0), "
        "('MAX', 10, '2028-01-01', 2, 2)"
    )
    conn.commit()
    return CartCraftApp(db)


def test_expired_coupon(app):
    with pytest.raises(CouponExpiredError):
        app.place_order(1, 1, 1, "OLD")


def test_maxed_coupon(app):
    with pytest.raises(CouponUsageLimitError):
        app.place_order(1, 1, 1, "MAX")