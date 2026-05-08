"""
schema_inspector.py — Dynamically reads all tables from PostgreSQL (Supabase).
Returns table names, column types, FK relationships, and sample rows.
"""
from core.database import execute_query

TABLES = [
    "specialties", "departments", "doctors", "patients", "staff",
    "appointments", "admissions", "diagnoses", "lab_orders",
    "prescriptions", "billing_invoices", "payments",
]

def get_columns(table: str) -> list[dict]:
    """Return column name, data_type for a given table in PostgreSQL."""
    try:
        query = f"""
            SELECT column_name, data_type, is_nullable 
            FROM information_schema.columns 
            WHERE table_name = '{table}'
            ORDER BY ordinal_position;
        """
        rows = execute_query(query)
        return [
            {
                "column_name": r["column_name"],
                "data_type": r["data_type"],
                "is_nullable": r["is_nullable"]
            } for r in rows
        ]
    except Exception:
        return []

def get_foreign_keys(table: str) -> list[dict]:
    """Return FK relationships for a given table in PostgreSQL."""
    try:
        query = f"""
            SELECT
                kcu.column_name, 
                ccu.table_name AS foreign_table,
                ccu.column_name AS foreign_column
            FROM 
                information_schema.table_constraints AS tc 
                JOIN information_schema.key_column_usage AS kcu
                  ON tc.constraint_name = kcu.constraint_name
                  AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage AS ccu
                  ON ccu.constraint_name = tc.constraint_name
                  AND ccu.table_schema = tc.table_schema
            WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_name='{table}';
        """
        rows = execute_query(query)
        return [
            {
                "column_name": r["column_name"],
                "foreign_table": r["foreign_table"],
                "foreign_column": r["foreign_column"]
            } for r in rows
        ]
    except Exception:
        return []

def get_sample_rows(table: str, limit: int = 2) -> list[dict]:
    """Return sample rows for context."""
    try:
        return execute_query(f"SELECT * FROM {table} LIMIT {limit}")
    except Exception:
        return []

def get_schema() -> dict:
    """
    Build a full schema dict using efficient queries.
    Uses information_schema to fetch columns and FKs in single batches.
    """
    schema = {t: {"columns": [], "foreign_keys": [], "sample_rows": []} for t in TABLES}
    
    # 1. Fetch all columns for all targeted tables in one query
    try:
        col_sql = f"SELECT table_name, column_name, data_type, is_nullable FROM information_schema.columns WHERE table_name IN ({','.join([f"'{t}'" for t in TABLES])}) ORDER BY ordinal_position"
        all_cols = execute_query(col_sql)
        for c in all_cols:
            schema[c['table_name']]["columns"].append({"column_name": c["column_name"], "data_type": c["data_type"], "is_nullable": c["is_nullable"]})
    except Exception as e:
        print(f"[Schema Optimizer] Columns fetch failed: {e}")

    # 2. Fetch all foreign keys for all targeted tables in one query
    try:
        fk_sql = f"""
            SELECT tc.table_name, kcu.column_name, ccu.table_name AS foreign_table, ccu.column_name AS foreign_column
            FROM information_schema.table_constraints AS tc 
            JOIN information_schema.key_column_usage AS kcu ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage AS ccu ON ccu.constraint_name = tc.constraint_name
            WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_name IN ({','.join([f"'{t}'" for t in TABLES])})
        """
        all_fks = execute_query(fk_sql)
        for f in all_fks:
            schema[f['table_name']]["foreign_keys"].append({"column_name": f["column_name"], "foreign_table": f["foreign_table"], "foreign_column": f["foreign_column"]})
    except Exception as e:
        print(f"[Schema Optimizer] FK fetch failed: {e}")

    # 3. Sample rows (Disabled for performance; prompt still works with Column info)
    # for table in TABLES:
    #     try:
    #         schema[table]["sample_rows"] = execute_query(f"SELECT * FROM {table} LIMIT 1")
    #     except Exception:
    #         pass
            
    return schema
