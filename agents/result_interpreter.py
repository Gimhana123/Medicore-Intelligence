"""
result_interpreter.py — Agent 3: Result Interpreter
Takes SQL result rows and produces:
  - chart_spec (type, axes, title) for Plotly
  - 2-3 sentence NL insight with specific data points
"""
import os
import json
import re
from groq import Groq
from dotenv import load_dotenv
from agents.messages import SQLOutput, ResultOutput

load_dotenv()

INTERPRETER_PROMPT = """You are a data analyst for MediCore Hospital.
Given a user question and SQL query result rows, you must return a JSON object with:

1. "chart_spec": A chart specification with these fields:
   - "type": one of "bar", "line", "pie", "table" (choose the most appropriate for the data)
   - "x_col": the column name for the x-axis (or labels for pie)
   - "y_col": the column name for the y-axis (or values for pie)
   - "title": a descriptive chart title
   - "color_col": (optional) column for color grouping

2. "insight": A 2-3 sentence plain English summary that:
   - For ANALYTICS (SELECT): Cites specific numbers from the data and highlights patterns.
   - For ACTIONS (INSERT/UPDATE): Confirms if the operation was successful. If the data shows "No Changes", explain that the record was not found or already up to date.
   - Mentions any notable patterns or outliers.

Rules:
- Use "bar" for comparisons, "line" for trends over time, "pie" for proportions, "table" for plain lists
- If there are fewer than 3 rows, prefer "table"
- Always include actual numbers in the insight
- Return ONLY valid JSON — no markdown, no backticks

Example response:
{"chart_spec": {"type": "bar", "x_col": "department", "y_col": "total_revenue", "title": "Revenue by Department"}, "insight": "The Oncology department generated the highest revenue at LKR 1,200,000. Cardiology follows closely at LKR 950,000. Together these two departments account for over 60% of total hospital revenue."}
"""

def run(question: str, sql_output: SQLOutput, rows: list[dict]) -> ResultOutput:
    """Interpret query results and produce chart spec + NL insight."""
    row_count = len(rows)

    if row_count == 0:
        return ResultOutput(
            rows=[],
            row_count=0,
            chart_spec={"type": "table", "title": "No Results"},
            insight="The query returned no results. This may mean no data matches the criteria, or the question needs to be rephrased.",
        )

    preview_rows = rows[:50]
    user_prompt = (
        f"User question: {question}\n"
        f"SQL executed: {sql_output.sql}\n"
        f"Number of rows returned: {row_count}\n"
        f"Result data (first {len(preview_rows)} rows):\n{json.dumps(preview_rows, default=str, indent=2)}"
    )

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": INTERPRETER_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.2,
            response_format={"type": "json_object"}
        )
        text = response.choices[0].message.content.strip()
        data = json.loads(text)
        chart_spec = data.get("chart_spec", {"type": "table", "title": "Results"})
        insight = data.get("insight", "Data retrieved successfully.")
    except Exception as e:
        chart_spec = _auto_detect_chart(rows)
        insight = f"Retrieved {row_count} records. Please review the data in the table below."

    return ResultOutput(
        rows=rows,
        row_count=row_count,
        chart_spec=chart_spec,
        insight=insight,
    )

def _auto_detect_chart(rows: list[dict]) -> dict:
    """Fallback: auto-detect a reasonable chart type from column names."""
    if not rows:
        return {"type": "table", "title": "Results"}
    cols = list(rows[0].keys())

    time_cols = [c for c in cols if any(t in c.lower() for t in ("date", "month", "year", "time"))]
    num_cols = [c for c in cols if any(n in c.lower() for n in ("count", "total", "amount", "revenue", "sum", "avg"))]

    if time_cols and num_cols:
        return {"type": "line", "x_col": time_cols[0], "y_col": num_cols[0], "title": "Trend Over Time"}
    if num_cols and len(cols) >= 2:
        label_col = [c for c in cols if c not in num_cols]
        x = label_col[0] if label_col else cols[0]
        return {"type": "bar", "x_col": x, "y_col": num_cols[0], "title": f"{num_cols[0]} by {x}"}
    return {"type": "table", "title": "Query Results"}
