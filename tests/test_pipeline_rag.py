"""
test_pipeline_rag.py — Verification script for RAG integration.
"""
from agents.orchestrator import run_pipeline

def test_rag_query():
    print("--- Testing RAG Query ---")
    question = "What are the visiting hours for the ICU?"
    result = run_pipeline(question)
    
    print(f"Question: {question}")
    print(f"Intent: {result.intent}")
    print(f"Insight: {result.insight}")
    print(f"Success: {result.success}")
    print(f"Latency: {result.latency_ms}ms")
    
    if result.intent == "knowledge_base" and result.success and "ICU" in result.insight:
        print("\n✅ RAG Test Passed!")
    else:
        print("\n❌ RAG Test Failed!")

def test_sql_query():
    print("\n--- Testing SQL Query (Consistency Check) ---")
    question = "How many total patients are registered?"
    result = run_pipeline(question)
    
    print(f"Question: {question}")
    print(f"Intent: {result.intent}")
    print(f"SQL: {result.sql}")
    print(f"Insight: {result.insight}")
    print(f"Success: {result.success}")
    
    if result.intent == "analytics_query" and result.success and result.sql:
        print("\n✅ SQL Test Passed!")
    else:
        print("\n❌ SQL Test Failed!")

if __name__ == "__main__":
    test_rag_query()
    test_sql_query()
