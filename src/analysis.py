import pandas as pd
from src.db import DatabaseManager


def run_analysis():
    db = DatabaseManager()
    with db.get_connection() as conn:
        conn.execute("""
            CREATE VIEW IF NOT EXISTS coupon_performance_view AS
            SELECT c.code,
                   COUNT(o.order_id) AS orders_count,
                   ROUND(SUM(o.discount_amount), 2) AS discount_cost,
                   ROUND(SUM(o.net_amount), 2) AS net_revenue,
                   ROUND(AVG(o.net_amount), 2) AS avg_order_val
            FROM coupons c
            JOIN orders o ON c.coupon_id = o.coupon_id
            GROUP BY c.code;
        """)
        print("\n--- SQL VIEW: Coupon Performance ---")
        print(pd.read_sql_query("SELECT * FROM coupon_performance_view", conn))

        cte_sql = """
            WITH normal AS (
                SELECT AVG(net_amount) AS base_aov
                FROM orders WHERE coupon_id IS NULL
            )
            SELECT v.code, v.discount_cost, v.net_revenue,
                   ROUND(v.avg_order_val - n.base_aov, 2) AS aov_lift,
                   RANK() OVER (ORDER BY v.net_revenue DESC) AS rev_rank
            FROM coupon_performance_view v, normal n;
        """
        print("\n--- CTE + WINDOW FUNCTION: Revenue Lift ---")
        print(pd.read_sql_query(cte_sql, conn))

        q = "SELECT * FROM orders WHERE order_date = '2026-08-15'"
        conn.execute("DROP INDEX IF EXISTS idx_orders_date")
        before = conn.execute(f"EXPLAIN QUERY PLAN {q}").fetchall()
        print("\nBEFORE INDEX:", [dict(r) for r in before])

        conn.execute("CREATE INDEX idx_orders_date ON orders(order_date)")
        after = conn.execute(f"EXPLAIN QUERY PLAN {q}").fetchall()
        print("AFTER INDEX: ", [dict(r) for r in after])

        orders_df = pd.read_sql_query("SELECT * FROM orders", conn)
        hols_df = pd.read_sql_query("SELECT * FROM public_holidays", conn)
        merged = orders_df.merge(
            hols_df, left_on="order_date", right_on="holiday_date", how="left"
        )
        merged["day_type"] = merged["name"].apply(
            lambda x: "Festival" if pd.notna(x) else "Normal"
        )
        print("\n--- PANDAS: Festival vs Normal Days ---")
        print(merged.groupby("day_type")["net_amount"].agg(["count", "mean", "sum"]))


if __name__ == "__main__":
    run_analysis()