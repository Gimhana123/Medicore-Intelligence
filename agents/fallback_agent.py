import os
from groq import Groq
from agents.messages import RouterOutput, FallbackOutput, UserQuery

UNSAFE_MESSAGE = (
    "⚠️ That request involves modifying or deleting data, which is not permitted. "
    "This system only supports read-only analytics queries."
)

AMBIGUOUS_MESSAGES = {
    "ambiguous": (
        "I'm not sure I understood your question clearly enough to generate a safe query. "
        "Could you be more specific? For example, specify a time period, department, or metric."
    ),
    "retry_exhausted": (
        "I tried {attempts} times but couldn't generate a valid query for your question. "
        "Here's what went wrong: {error}\n\n"
        "Try rephrasing your question or simplify it — for example: "
        "'Show total revenue by department for 2024'."
    ),
    "execution_error": (
        "The query ran into a database error: {error}\n\n"
        "Please try again with a slightly different question."
    ),
}

CONVERSATIONAL_PROMPT = """You are a helpful and friendly hospital assistant for the MediCore Hospital CRM.
The user is engaging in small talk, greeting you, or asking general questions about what you can do.

Your typical capabilities:
- Answering analytics questions about hospital revenue, admissions, and appointments.
- Providing details about specific departments and specialists.
- Visualizing trends (charts).

Be concise, professional, and empathetic. Do not use markdown headers.
"""


def run_for_router(router_output: RouterOutput, user_query: UserQuery) -> FallbackOutput:
    """Called when router decides the query is conversational, ambiguous or unsafe."""
    if router_output.intent == "unsafe":
        return FallbackOutput(
            message=UNSAFE_MESSAGE,
            reason="unsafe_query",
            suggestion="Try asking analytics questions like 'Show revenue by department'.",
        )

    if router_output.intent == "conversational":
        # Use LLM for a natural response to greetings/small talk
        try:
            client = Groq(api_key=os.getenv("GROQ_API_KEY"))
            response = client.chat.completions.create(
                messages=[
                    {"role": "system", "content": CONVERSATIONAL_PROMPT},
                    {"role": "user", "content": user_query.question}
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.7,
            )
            llm_text = response.choices[0].message.content.strip()
            return FallbackOutput(
                message=llm_text,
                reason="conversational",
                suggestion="Ask me a data question, e.g., 'Who is the top specialist?'"
            )
        except Exception:
            return FallbackOutput(
                message="Hello! I'm your MediCore Assistant. How can I help you today?",
                reason="conversational",
                suggestion="Try asking 'Show me our departments'"
            )

    return FallbackOutput(
        message=AMBIGUOUS_MESSAGES["ambiguous"],
        reason="ambiguous_query",
        suggestion="Add more context: specify a time period, department, or specific metric.",
    )


def run_for_retry_failure(attempts: int, last_error: str) -> FallbackOutput:
    """Called when SQL generator exhausts all retries."""
    return FallbackOutput(
        message=AMBIGUOUS_MESSAGES["retry_exhausted"].format(
            attempts=attempts, error=last_error
        ),
        reason="retry_exhausted",
        suggestion="Try a simpler phrasing or break the question into smaller parts.",
    )


def run_for_execution_error(error: str) -> FallbackOutput:
    """Called when query validation or DB execution fails unexpectedly."""
    return FallbackOutput(
        message=AMBIGUOUS_MESSAGES["execution_error"].format(error=error),
        reason="execution_error",
        suggestion="Check that your question references valid hospital data.",
    )
