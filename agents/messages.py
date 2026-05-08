"""
messages.py — Pydantic message contracts for structured agent communication.
"""
from pydantic import BaseModel, Field
from typing import Any


class UserQuery(BaseModel):
    question: str
    session_id: str = "default"


class RouterOutput(BaseModel):
    intent: str  # analytics_query | comparison | trend | ambiguous | unsafe | knowledge_base
    confidence: float = Field(ge=0.0, le=1.0)
    routed_to: str  # sql_generator | fallback_agent | rag_agent
    reasoning: str = ""


class SQLOutput(BaseModel):
    sql: str
    validated: bool
    attempts: int
    validation_error: str = ""
    fallback_message: str = ""


class ResultOutput(BaseModel):
    rows: list[dict]
    row_count: int
    chart_spec: dict  # { type, x_col, y_col, title, color_col? }
    insight: str      # 2-3 sentence NL insight with specific numbers


class FallbackOutput(BaseModel):
    message: str
    reason: str
    suggestion: str = ""


class PipelineResult(BaseModel):
    question: str
    intent: str = ""
    sql: str = ""
    rows: list[dict] = []
    row_count: int = 0
    chart_spec: dict = {}
    insight: str = ""
    error: str = ""
    fallback_message: str = ""
    attempts: int = 0
    latency_ms: float = 0.0
    success: bool = False
