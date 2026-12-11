import os
import sqlite3
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


class DatabaseManager:
    def __init__(self, db_path=None):
        self.db_path = db_path or os.getenv("DB_PATH", "cartcraft.db")

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_db(self, schema_file="schema.sql"):
        sql = Path(schema_file).read_text(encoding="utf-8")
        with self.get_connection() as conn:
            conn.executescript(sql)