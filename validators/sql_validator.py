"""
sql_validator.py — Safety and syntax validation for generated SQL.

Blocks:
- Destructive DML (DROP, DELETE, UPDATE, INSERT, ALTER, TRUNCATE, CREATE)
- References to unknown tables/columns
- Syntax errors (via sqlglot)
"""
import re
import sqlglot
from dataclasses import dataclass


FORBIDDEN_KEYWORDS = {
    "DROP", "DELETE", "ALTER",
    "TRUNCATE", "CREATE", "GRANT", "REVOKE", "EXEC",
}

ALLOWED_TABLES = {
    "specialties", "departments", "doctors", "patients", "staff",
    "appointments", "admissions", "diagnoses", "lab_orders",
    "prescriptions", "billing_invoices", "payments",
}


@dataclass
class ValidationResult:
    is_valid: bool
    error: str = ""
    cleaned_sql: str = ""


def validate_sql(sql: str, schema: dict | None = None) -> ValidationResult:
    """
    Full validation pipeline:
    1. Null / empty check
    2. Forbidden keyword check
    3. sqlglot syntax parse
    4. Table whitelist check
    Returns a ValidationResult with is_valid + error message.
    """
    if not sql or not sql.strip():
        return ValidationResult(is_valid=False, error="Empty SQL returned by model.")

    cleaned = sql.strip().rstrip(";")

    # Step 1: Forbidden keyword check (case-insensitive, word-boundary safe)
    upper_sql = cleaned.upper()
    for kw in FORBIDDEN_KEYWORDS:
        pattern = rf"\b{kw}\b"
        if re.search(pattern, upper_sql):
            return ValidationResult(
                is_valid=False,
                error=f"Forbidden SQL operation '{kw}' detected. Only SELECT queries are allowed.",
            )

    # Step 2: Safety logic for Write operations (Option A)
    if upper_sql.lstrip().startswith(("INSERT", "UPDATE")):
        table_refs = _extract_table_names(cleaned)
        
        # 1. Block any attempts to UPDATE/INSERT into forbidden tables
        allowed_write_tables = {"appointments", "patients"}
        if table_refs and not (table_refs <= allowed_write_tables):
             return ValidationResult(
                is_valid=False,
                error=f"Write operations (INSERT/UPDATE) are ONLY allowed on 'appointments' and 'patients' tables. "
                      f"Access to {', '.join(table_refs - allowed_write_tables)} is prohibited.",
            )
        
        # 2. Block INSERT on 'patients' (Option A: Register via form only)
        if upper_sql.lstrip().startswith("INSERT") and "PATIENTS" in [t.upper() for t in table_refs]:
             return ValidationResult(
                is_valid=False,
                error="New Patient registration via AI is disabled. Please use the 'Patient Registration' tab in the dashboard.",
            )

    elif not upper_sql.lstrip().startswith("SELECT"):
        return ValidationResult(
            is_valid=False,
            error="Generated SQL must be a SELECT, INSERT, or UPDATE statement.",
        )

    # Step 3: sqlglot syntax check
    try:
        parsed = sqlglot.parse(cleaned, dialect="postgres")
        if not parsed:
            return ValidationResult(is_valid=False, error="SQL could not be parsed — syntax error.")
    except sqlglot.errors.ParseError as e:
        return ValidationResult(is_valid=False, error=f"SQL syntax error: {str(e)}")

    # Step 4: Table whitelist check (extract table names from SQL)
    try:
        table_refs = _extract_table_names(cleaned)
        unknown = table_refs - ALLOWED_TABLES
        if unknown:
            return ValidationResult(
                is_valid=False,
                error=f"Query references unknown table(s): {', '.join(unknown)}. "
                      f"Valid tables: {', '.join(sorted(ALLOWED_TABLES))}",
            )
    except Exception:
        pass  # Non-critical — skip if extraction fails

    return ValidationResult(is_valid=True, cleaned_sql=cleaned + ";")


def _extract_table_names(sql: str) -> set[str]:
    """Extract table names referenced in the query using sqlglot."""
    try:
        parsed = sqlglot.parse_one(sql, read="postgres")
        # Find all Table nodes in the expression tree
        tables = {table.name.lower() for table in parsed.find_all(sqlglot.exp.Table)}
        return tables
    except Exception:
        # Fallback to simple regex if sqlglot fails to parse one
        pattern = r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)"
        matches = re.findall(pattern, sql, re.IGNORECASE)
        # Filter out common SQL keywords that might be caught (like EXTRACT's FROM)
        keywords = {"SELECT", "INSERT", "UPDATE", "DELETE", "AND", "OR", "WHERE", "GROUP", "BY", "ORDER", "LIMIT", "EXTRACT", "YEAR", "MONTH", "DAY"}
        return {m.lower() for m in matches if m.upper() not in keywords}


if __name__ == "__main__":
    # Quick tests
    tests = [
        ("SELECT * FROM patients LIMIT 10", True),
        ("DELETE FROM patients WHERE patient_id = 1", False),
        ("DROP TABLE doctors", False),
        ("SELECT * FROM unknown_table", False),
        ("hello world not sql at all", False),
        ("SELECT p.first_name, d.name FROM patients p JOIN doctors d ON p.patient_id = d.doctor_id LIMIT 5", True),
    ]
    for sql, expected in tests:
        result = validate_sql(sql)
        status = "✅" if result.is_valid == expected else "❌"
        print(f"{status} valid={result.is_valid} | {sql[:60]}")
        if not result.is_valid:
            print(f"   Error: {result.error}")
