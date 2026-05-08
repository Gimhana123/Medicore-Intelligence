"""
rag_agent.py — Agent for handling knowledge base queries.
Retrieves context using rag_engine and generates a natural response.
"""
import os
from groq import Groq
from dotenv import load_dotenv
from core import rag_engine
from agents.messages import UserQuery, PipelineResult

load_dotenv()

RAG_SYSTEM_PROMPT = """You are a helpful hospital assistant for MediCore. 
Your goal is to answer the user's question using the provided context from our official documents.

Guidelines:
1. Use ONLY the provided context to answer the question. 
2. If the answer is not in the context, politely inform the user that you don't have that information and suggest they contact the department directly.
3. Keep the tone professional, empathetic, and concise.
4. If appropriate, cite the source of the information (e.g., "According to the Hospital Policy...").

Context:
{context}
"""

def run(query: UserQuery) -> str:
    """Run the RAG agent: Retrieve context and generate response."""
    # 1. Retrieve relevant context
    search_results = rag_engine.search(query.question, top_k=3)
    
    if not search_results:
        return "I'm sorry, I couldn't find any information regarding that in our hospital records."
    
    context_text = "\n---\n".join([r['content'] for r in search_results])
    
    # 2. Generate response using Groq
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    
    response = client.chat.completions.create(
        messages=[
            {"role": "system", "content": RAG_SYSTEM_PROMPT.format(context=context_text)},
            {"role": "user", "content": query.question}
        ],
        model="llama-3.3-70b-versatile",
        temperature=0.2,
    )
    
    return response.choices[0].message.content.strip()
