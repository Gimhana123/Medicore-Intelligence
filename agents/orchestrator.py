"""
orchestrator.py — Pipeline glue with LangFuse observability.
Chains: Router → SQL Generator → DB Executor → Result Interpreter (or Fallback)
Saves trace JSON to traces/ folder.
"""
import os
import time
from datetime import datetime
from dotenv import load_dotenv

from agents import intent_router, sql_generator, result_interpreter, fallback_agent, rag_agent
from agents.messages import UserQuery, PipelineResult
from core.database import execute_query, execute_action
from core.schema_inspector import get_schema

load_dotenv()

# LangFuse setup (graceful degradation if keys not set)
try:
    from langfuse import Langfuse
    _lf = Langfuse(
        public_key=os.getenv("LANGFUSE_PUBLIC_KEY", ""),
        secret_key=os.getenv("LANGFUSE_SECRET_KEY", ""),
        host=os.getenv("LANGFUSE_BASE_URL") or os.getenv("LANGFUSE_HOST") or "https://cloud.langfuse.com",
    )
    LANGFUSE_ENABLED = bool(os.getenv("LANGFUSE_PUBLIC_KEY")) and os.getenv("LANGFUSE_PUBLIC_KEY") != "pk-lf-your-key"
    print(f"[Langfuse] Enabled: {LANGFUSE_ENABLED}")
    if LANGFUSE_ENABLED:
        # Quick auth check to verify keys are valid
        if not _lf.auth_check():
            print("[Langfuse] Authentication FAILED. Check your keys.")
            LANGFUSE_ENABLED = False
except Exception as e:
    LANGFUSE_ENABLED = False
    print(f"[Langfuse] Init Error: {e}")
    _lf = None

# Cache schema to avoid repeated DB calls in a session
_schema_cache: dict | None = None


def _get_schema():
    global _schema_cache
    if _schema_cache is None:
        _schema_cache = get_schema()
    return _schema_cache


def run_pipeline(question: str, session_id: str = "default") -> PipelineResult:
    """
    Orchestrates the pipeline using LangGraph.
    """
    from agents.graph import run_graph
    
    # LangFuse trace (top-level)
    lf_trace = None
    if LANGFUSE_ENABLED and _lf:
        try:
            lf_trace = _lf.start_observation(name="nl2sql-langgraph", input={"question": question})
        except Exception:
            pass

    # Run the graph
    result = run_graph(question, session_id)

    # End trace
    if lf_trace:
        try:
            output_data = {
                "intent": result.intent,
                "success": result.success,
                "insight": result.insight or result.fallback_message
            }
            lf_trace.update(output=output_data)
            if not result.success:
                lf_trace.update(level="WARNING")
            lf_trace.end()
        except Exception:
            pass

    return result


def _make_error_result(question: str, error: str, start_time: float) -> PipelineResult:
    # This is kept for backward compatibility if needed, though run_graph handles errors now
    latency = round((time.time() - start_time) * 1000, 1)
    return PipelineResult(
        question=question,
        error=error,
        fallback_message=f"An unexpected error occurred: {error}",
        latency_ms=latency,
        success=False,
    )
