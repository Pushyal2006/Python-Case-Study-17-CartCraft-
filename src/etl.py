import logging
import os
from pathlib import Path
import pandas as pd
import requests
from dotenv import load_dotenv
from src.db import DatabaseManager

load_dotenv()
Path("logs").mkdir(exist_ok=True)
logging.basicConfig(
    filename=os.getenv("LOG_FILE", "logs/cartcraft.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


def fetch_holidays():
    url = os.getenv(
        "HOLIDAY_API_URL",
        "https://date.nager.at/api/v3/PublicHolidays/2026/IN"
    )
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        df = pd.DataFrame(resp.json())[["date", "name"]]
        logging.info("Fetched %d holidays from API.", len(df))
        return df
    except Exception as exc:
        logging.warning("API failed (%s). Using fallback holidays.", exc)
        return pd.DataFrame([
            {"date": "2026-01-26", "name": "Republic Day"},
            {"date": "2026-08-15", "name": "Independence Day"},
            {"date": "2026-10-02", "name": "Gandhi Jayanti"},
        ])


def clean_products():
    rows = []
    for i in range(101, 1151):
        sku = f"SKU-{i if i <= 1100 else i - 50:04d}"
        price = None if i % 25 == 0 else round(100 + i * 2.5, 2)
        cat = " electronics " if i % 2 == 0 else "FASHION"
        rows.append({
            "sku": sku,
            "name": f"ETL Item {i}",
            "category": cat,
            "price": price
        })

    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["sku"])
    df["category"] = df["category"].str.strip().str.title()
    df["price"] = df["price"].fillna(df["price"].median())
    logging.info("Cleaned %d unique products.", len(df))
    return df


def run_etl():
    db = DatabaseManager()
    db.init_db()
    holidays_df = fetch_holidays()
    products_df = clean_products()

    with db.get_connection() as conn:
        for _, row in holidays_df.iterrows():
            conn.execute(
                "INSERT OR IGNORE INTO public_holidays (holiday_date, name) "
                "VALUES (?, ?)",
                (row["date"], row["name"])
            )
        for _, row in products_df.iterrows():
            conn.execute(
                "INSERT OR IGNORE INTO products (sku, name, category, price) "
                "VALUES (?, ?, ?, ?)",
                (row["sku"], row["name"], row["category"], float(row["price"]))
            )
        conn.commit()
    logging.info("ETL completed successfully.")
    print("ETL Done! Check logs/cartcraft.log")


if __name__ == "__main__":
    run_etl()