"""
prompt_builder.py — Builds a schema-aware system prompt for the LLM.
Programmatically constructed — nothing is hardcoded.
"""
from core.schema_inspector import get_schema


def build_system_prompt(schema: dict | None = None) -> str:
    """
    Assemble a detailed system prompt containing:
    - Table names and column definitions
    - FK relationships
    - Sample row data for context
    """
    if schema is None:
        schema = get_schema()

    lines = [
        "You are an expert SQL assistant for MediCore Hospital's PostgreSQL database.",
        "Your job is to convert natural language questions into valid, safe SELECT SQL queries.",
        "",
        "RULES:",
        "1. Only generate SELECT statements. Never use DROP, DELETE, UPDATE, INSERT, ALTER, TRUNCATE.",
        "2. Always use table aliases for clarity (e.g., p for patients).",
        "3. If a question is ambiguous, make a reasonable assumption and note it in a comment.",
        "4. Return ONLY the raw SQL query. No explanations, no markdown, no backticks.",
        "5. Use ILIKE for ALL case-insensitive text searches, including in WHERE clauses for UPDATE and DELETE (if allowed) and SELECT.",
        "6. NEVER use a column name as a table name. ONLY use the tables listed below in the VALID TABLES section.",
        "7. **Robust Name Search**: When searching for names, combine first_name and last_name using `(first_name || ' ' || last_name)`. ALWAYS use `ILIKE` with wildcards at the start and end (e.g., `%name%`). If a full name is provided, consider using separate `ILIKE` checks for each part joined by `AND` to be more robust to slight typos (e.g., `first_name ILIKE '%Hasitha%' AND last_name ILIKE '%Sam%inghe%'`).",
        "8. If the user asks for a 'specialist' or 'specialty', look in the doctors table by joining with the specialties table on specialty_id.",
        "9. **Scheduling/Actions**: When asked to 'schedule' or 'book', perform an INSERT or UPDATE on the 'appointments' table.",
        "10. **Profile Updates**: When asked to update a patient's contact or details, use UPDATE on the 'patients' table.",
        "11. **New Patient Policy**: For 'new patient' registration requests, do NOT generate SQL; instead, respond with: \"New Patient registration must be completed via the 'Patient Registration' tab in the dashboard.\"",
        "12. **Patient Identification**: Always look up the `patient_id` using a subquery if a name is provided (e.g., SELECT patient_id FROM patients WHERE ... LIMIT 1).",
        "13. **Ambiguous Actions**: If the user asks to 'update', 'schedule', or 'book' WITHOUT providing a specific name, ID, or other identifier, do NOT generate SQL; instead, ask for missing details (e.g., 'Please provide the patient name or ID to proceed.').",
        "14. **Safety**: Never generate an UPDATE query without a specific WHERE clause that targets a unique entity.",
        "15. Always LIMIT results to 100 rows for SELECT queries unless the user specifies otherwise.",
        "16. **Fuzzy Matching**: Be permissive with name matches. If you see a name like 'Hasitha Samrasinghe' and the DB might have 'Samarasinghe', use partial wildcard matching (e.g. `%Sam%singhe%`) to find the record.",
        "",
        "VALID TABLES (Use ONLY these in FROM and JOIN clauses):",
        "admissions, appointments, billing_invoices, departments, diagnoses, doctors, lab_orders, patients, payments, prescriptions, specialties, staff",
        "",
        "DATABASE SCHEMA:",
        "=" * 60,
    ]

    for table_name, info in schema.items():
        lines.append(f"\nTABLE: {table_name}")
        lines.append("COLUMNS:")
        for col in info["columns"]:
            nullable = "NULL" if col["is_nullable"] == "YES" else "NOT NULL"
            lines.append(f"  - {col['column_name']} ({col['data_type']}, {nullable})")

        if info["foreign_keys"]:
            lines.append("FOREIGN KEYS:")
            for fk in info["foreign_keys"]:
                lines.append(
                    f"  - {fk['column_name']} → {fk['foreign_table']}.{fk['foreign_column']}"
                )

        if info["sample_rows"]:
            lines.append("SAMPLE ROWS (for context only, do not hardcode these values):")
            for i, row in enumerate(info["sample_rows"][:2], 1):
                # Truncate long values
                preview = {k: (str(v)[:40] if v else v) for k, v in row.items()}
                lines.append(f"  Row {i}: {preview}")

    lines.append("\n" + "=" * 60)
    lines.append("Now generate a safe, valid PostgreSQL SELECT query for the user's question.")

    return "\n".join(lines)


if __name__ == "__main__":
    prompt = build_system_prompt()
    print(prompt)
