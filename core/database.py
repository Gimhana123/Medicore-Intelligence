"""
database.py — Supabase PostgreSQL connection and query executor.
"""
import os
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    """Return a psycopg2 connection to Supabase PostgreSQL."""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "db.alaxskahwvdhbwqcjqqz.supabase.co"),
        port=int(os.getenv("DB_PORT", 6543)),
        dbname=os.getenv("DB_NAME", "postgres"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        sslmode="require",
        connect_timeout=5,
        options="-c statement_timeout=5000"
    )


def execute_query(sql: str) -> list[dict]:
    """
    Execute a SELECT query and return results as a list of dicts.
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql)
            rows = cur.fetchall()
            return [dict(row) for row in rows]
    finally:
        conn.close()


def execute_action(sql: str) -> bool:
    """
    Execute an INSERT, UPDATE, or DELETE query.
    Returns True if successful.
    """
    conn = get_connection()
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.rowcount
    except Exception as e:
        print(f"[Action Error] {e}")
        return -1
    finally:
        conn.close()


def test_connection() -> bool:
    """Quick connectivity test — returns True if DB is reachable."""
    try:
        # Check patients table
        rows = execute_query("SELECT COUNT(*) AS cnt FROM patients")
        print(f"[DB] Connected. patients table has {rows[0]['cnt']} rows.")
        return True
    except Exception as e:
        print(f"[DB ERROR] {e}")
        return False

if __name__ == "__main__":
    test_connection()
