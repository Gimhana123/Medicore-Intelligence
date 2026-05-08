"""
intent_router.py — Agent 1: Intent Router
Classifies user query intent and decides routing.
"""
import os
import json
import re
from groq import Groq
from dotenv import load_dotenv
from agents.messages import UserQuery, RouterOutput

load_dotenv()

ROUTER_PROMPT = """You are a highly accurate intent classifier for a hospital NL2SQL platform.
Classify the user's question into EXACTLY ONE of these categories:

- analytics_query: Viewing, listing, counting, averaging, or summing hospital data. 
    Examples: 
    * "average age of cardiology patients"
    * "list patients in ICU during 2024"
    * "show total revenue per month"
    * "who handled the most appointments?"
- action_query: INSERT/UPDATE operations. 
    Examples: "schedule appointment for John", "update patient 5's phone number"
- knowledge_base: Questions about hospital policies, rules, parking, or hours.
    Examples: "visiting hours", "parking location", "policy for maternity ward"
- conversational: Greetings, thanks, or "who are you?".
- ambiguous: ONLY for extremely vague questions that have NO keywords related to hospital data or policies. e.g. "tell me", "what is it?", "can you help?"
- unsafe: Requests to DELETE, DROP, or bypass security.

CRITICAL RULES:
1. If the question mentions specific entities (patients, doctors, departments, dates, diagnoses), it is ALMOST ALWAYS an 'analytics_query'.
2. NEVER mark a question as 'ambiguous' if it specifies a metric (avg, total, list) and a subject (ICU, cardiology, 2024).
3. Be permissive—if you can identify a relevant table or policy area, route it!

Respond ONLY with a JSON object:
{"intent": "<intent>", "confidence": <0.0-1.0>, "reasoning": "<one sentence>"}
"""

def run(query: UserQuery) -> RouterOutput:
    """Classify the user's intent and route accordingly."""
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    
    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": ROUTER_PROMPT},
                {"role": "user", "content": f"User question: {query.question}"}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.1,
            response_format={"type": "json_object"}
        )
        text = response.choices[0].message.content.strip()
        data = json.loads(text)
        
        intent = data.get("intent", "ambiguous")
        confidence = float(data.get("confidence", 0.5))
        reasoning = data.get("reasoning", "")

        # Route conversational/unsafe/ambiguous to fallback for a natural response
        # knowledge_base queries go to rag_agent
        # analytics_query and action_query go to sql_generator
        if intent == "knowledge_base":
            routed_to = "rag_agent"
        elif intent in ("conversational", "ambiguous", "unsafe"):
            routed_to = "fallback_agent"
        else:
            routed_to = "sql_generator"

        return RouterOutput(
            intent=intent,
            confidence=confidence,
            routed_to=routed_to,
            reasoning=reasoning,
        )
    except Exception as e:
        print(f"[Router Error] {e}")
        return RouterOutput(
            intent="ambiguous",
            confidence=0.5,
            routed_to="fallback_agent",
            reasoning="Could not parse router response.",
        )
