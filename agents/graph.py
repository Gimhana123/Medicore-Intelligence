"""
graph.py — LangGraph orchestration for MediCore agents.
"""
from typing import TypedDict, Annotated, List, Union, Optional
from langgraph.graph import StateGraph, END

from agents import intent_router, sql_generator, result_interpreter, fallback_agent, rag_agent
from agents.messages import UserQuery, RouterOutput, SQLOutput, ResultOutput, PipelineResult, FallbackOutput
from core.database import execute_query, execute_action
from core.schema_inspector import get_schema

# Cache schema
_schema_cache = None

def _get_schema():
    global _schema_cache
    if _schema_cache is None:
        _schema_cache = get_schema()
    return _schema_cache

class AgentState(TypedDict):
    """The state object passed between nodes in the graph."""
    question: str
    session_id: str
    router_output: Optional[RouterOutput]
    sql_output: Optional[SQLOutput]
    rows: Optional[List[dict]]
    result_output: Optional[ResultOutput]
    fallback_output: Optional[FallbackOutput]
    error: Optional[str]
    success: bool
    latency_ms: float

# --- Nodes ---

def router_node(state: AgentState) -> AgentState:
    """Classifies intent and routes the query."""
    query = UserQuery(question=state["question"], session_id=state["session_id"])
    try:
        output = intent_router.run(query)
        return {**state, "router_output": output}
    except Exception as e:
        return {**state, "error": f"Router failed: {e}", "success": False}

def rag_node(state: AgentState) -> AgentState:
    """Handles knowledge base queries using RAG."""
    query = UserQuery(question=state["question"], session_id=state["session_id"])
    try:
        insight = rag_agent.run(query)
        # Wrap insight in a dummy result output for consistency
        res = ResultOutput(
            rows=[],
            row_count=0,
            chart_spec={},
            insight=insight
        )
        return {**state, "result_output": res, "success": True}
    except Exception as e:
        return {**state, "error": f"RAG failed: {e}", "success": False}

def sql_gen_node(state: AgentState) -> AgentState:
    """Generates and validates SQL."""
    schema = _get_schema()
    try:
        output = sql_generator.run(state["question"], state["router_output"], schema)
        return {**state, "sql_output": output}
    except Exception as e:
        return {**state, "error": f"SQL Generator failed: {e}", "success": False}

def db_execute_node(state: AgentState) -> AgentState:
    """Executes the generated SQL."""
    sql_output = state["sql_output"]
    router_output = state["router_output"]
    
    if not sql_output or not sql_output.validated:
        # This shouldn't happen if edges are correct, but safety first
        return {**state, "error": "SQL not validated", "success": False}
        
    try:
        if router_output.intent == "action_query":
            affected_rows = execute_action(sql_output.sql)
            rows = [{"status": "Success", "affected_rows": affected_rows}] if affected_rows > 0 else [{"status": "No Changes", "affected_rows": 0}]
        else:
            rows = execute_query(sql_output.sql)
        return {**state, "rows": rows}
    except Exception as e:
        # Move to fallback for execution error
        fb = fallback_agent.run_for_execution_error(str(e))
        return {**state, "fallback_output": fb, "success": False}

def result_interpret_node(state: AgentState) -> AgentState:
    """Interprets the DB results."""
    try:
        output = result_interpreter.run(state["question"], state["sql_output"], state["rows"])
        return {**state, "result_output": output, "success": True}
    except Exception:
        # Fallback to raw data if interpretation fails
        res = ResultOutput(
            rows=state["rows"],
            row_count=len(state["rows"]),
            chart_spec={"type": "table", "title": "Results"},
            insight="Data retrieved successfully."
        )
        return {**state, "result_output": res, "success": True}

def fallback_node(state: AgentState) -> AgentState:
    """Handles various failure cases."""
    # Determine which fallback to run based on where we are
    if state.get("error"):
        fb = FallbackOutput(message=state["error"], reason="System Error")
    elif state.get("router_output") and state["router_output"].routed_to == "fallback_agent":
        fb = fallback_agent.run_for_router(state["router_output"], UserQuery(question=state["question"]))
    elif state.get("sql_output") and not state["sql_output"].validated:
        fb = fallback_agent.run_for_retry_failure(state["sql_output"].attempts, state["sql_output"].validation_error)
    else:
        fb = FallbackOutput(message="I'm sorry, I encountered an issue processing your request.", reason="Unknown")
        
    return {**state, "fallback_output": fb, "success": False}

# --- Conditional Edges ---

def route_after_router(state: AgentState):
    if state.get("error"):
        return "fallback"
    
    routed_to = state["router_output"].routed_to
    if routed_to == "rag_agent":
        return "rag"
    elif routed_to == "sql_generator":
        return "sql_gen"
    else:
        return "fallback"

def route_after_sql_gen(state: AgentState):
    if state.get("error"):
        return "fallback"
    
    sql_output = state["sql_output"]
    if sql_output.validated:
        return "db_execute"
    else:
        return "fallback"

def route_after_db_execute(state: AgentState):
    if state.get("fallback_output"):
        return "fallback"
    return "result_interpret"

# --- Graph Definition ---

workflow = StateGraph(AgentState)

workflow.add_node("router", router_node)
workflow.add_node("rag", rag_node)
workflow.add_node("sql_gen", sql_gen_node)
workflow.add_node("db_execute", db_execute_node)
workflow.add_node("result_interpret", result_interpret_node)
workflow.add_node("fallback", fallback_node)

workflow.set_entry_point("router")

workflow.add_conditional_edges(
    "router",
    route_after_router,
    {
        "rag": "rag",
        "sql_gen": "sql_gen",
        "fallback": "fallback"
    }
)

workflow.add_conditional_edges(
    "sql_gen",
    route_after_sql_gen,
    {
        "db_execute": "db_execute",
        "fallback": "fallback"
    }
)

workflow.add_conditional_edges(
    "db_execute",
    route_after_db_execute,
    {
        "result_interpret": "result_interpret",
        "fallback": "fallback"
    }
)

workflow.add_edge("rag", END)
workflow.add_edge("result_interpret", END)
workflow.add_edge("fallback", END)

app = workflow.compile()

def run_graph(question: str, session_id: str = "default") -> PipelineResult:
    """Interface to run the LangGraph workflow."""
    import time
    start_time = time.time()
    
    initial_state = {
        "question": question,
        "session_id": session_id,
        "router_output": None,
        "sql_output": None,
        "rows": None,
        "result_output": None,
        "fallback_output": None,
        "error": None,
        "success": False,
        "latency_ms": 0.0
    }
    
    final_state = app.invoke(initial_state)
    
    latency = round((time.time() - start_time) * 1000, 1)
    
    # Map final state back to PipelineResult
    res = PipelineResult(
        question=question,
        latency_ms=latency,
        success=final_state["success"]
    )
    
    if final_state.get("router_output"):
        res.intent = final_state["router_output"].intent
        
    if final_state.get("sql_output"):
        res.sql = final_state["sql_output"].sql
        res.attempts = final_state["sql_output"].attempts
        
    if final_state.get("result_output"):
        ro = final_state["result_output"]
        res.rows = ro.rows
        res.row_count = ro.row_count
        res.chart_spec = ro.chart_spec
        res.insight = ro.insight
    elif final_state.get("rows"):
        res.rows = final_state["rows"]
        res.row_count = len(final_state["rows"])
        
    if final_state.get("fallback_output"):
        res.fallback_message = final_state["fallback_output"].message
        
    if final_state.get("error"):
        res.error = final_state["error"]
        
    return res
