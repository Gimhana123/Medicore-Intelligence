"""
sql_generator.py — Agent 2: SQL Generator + Validator
Generates SQL using Groq + schema-aware prompt.
Retries up to 3 times on validation failure.
"""
import os
import re
from groq import Groq
from dotenv import load_dotenv

from agents.messages import RouterOutput, SQLOutput
from core.prompt_builder import build_system_prompt
from validators.sql_validator import validate_sql

load_dotenv()

MAX_RETRIES = 3

def run(question: str, router_output: RouterOutput, schema: dict) -> SQLOutput:
    """
    Generate a validated SQL query for the given question.
    Retries up to MAX_RETRIES times, incorporating validation errors as feedback.
    """
    system_prompt = build_system_prompt(schema)
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    last_error = ""
    for attempt in range(1, MAX_RETRIES + 1):
        user_message = question
        if last_error and attempt > 1:
            user_message = (
                f"{question}\n\n"
                f"[Attempt {attempt}/{MAX_RETRIES}] "
                f"Your previous SQL had this error: {last_error}\n"
                f"Please fix and return only the corrected SQL."
            )

        try:
            response = client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.1,
            )
            raw_sql = _clean_sql(response.choices[0].message.content)
            
            # --- IMPROVED: Strip comments before checking if it is SQL ---
            sql_check = re.sub(r"--.*?\n", "", raw_sql).strip().upper()
            
            # ── NEW: Detect if LLM is asking for more info instead of SQL ──
            if not sql_check.startswith(("SELECT", "INSERT", "UPDATE")):
                 return SQLOutput(
                    sql="",
                    validated=False,
                    attempts=attempt,
                    fallback_message=raw_sql # Pass the clarification message through
                )

            validation = validate_sql(raw_sql, schema)

            if validation.is_valid:
                return SQLOutput(
                    sql=validation.cleaned_sql,
                    validated=True,
                    attempts=attempt,
                )
            else:
                last_error = validation.error

        except Exception as e:
            last_error = str(e)

    # All retries exhausted
    return SQLOutput(
        sql="",
        validated=False,
        attempts=MAX_RETRIES,
        validation_error=last_error,
    )

def _clean_sql(text: str) -> str:
    """Strip markdown code fences and whitespace from LLM response."""
    text = re.sub(r"```(?:sql)?", "", text, flags=re.IGNORECASE)
    text = text.replace("```", "")
    return text.strip()
