# MediCore Intelligence Platform 🏥

> A production-grade, **LangGraph**-orchestrated, Multi-Agent **Natural Language to SQL (NL2SQL)** platform built for hospital operations. Ask plain-English questions, get instant AI-powered insights, interactive Plotly charts, and secure data access — all powered by Groq + Supabase.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.32+-FF4B4B?logo=streamlit&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Orchestrator-6c47ff?logo=langchain&logoColor=white)
![LLM](https://img.shields.io/badge/LLM-Groq%20Llama%203.3%2070B-f56528?logo=meta&logoColor=white)
![Database](https://img.shields.io/badge/Database-Supabase%20PostgreSQL-3ecf8e?logo=supabase&logoColor=white)
![Observability](https://img.shields.io/badge/Tracing-LangFuse-orange)

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🤖 **LangGraph Orchestration** | State-machine graph manages agent routing with clean error paths |
| 🧠 **Intent Router Agent** | Classifies queries: `analytics`, `knowledge_base`, `conversational`, `unsafe` |
| 🛢️ **SQL Generator Agent** | Schema-aware SQL generation with 3-retry self-correction loop |
| 📚 **RAG Agent** | Answers hospital policy questions using an indexed knowledge base |
| 📊 **Result Interpreter Agent** | Converts raw DB rows into NL insights + dynamic Plotly charts |
| 🛡️ **SQL Validator** | Strictly blocks all DML (`DROP`, `DELETE`, `TRUNCATE`) via `sqlglot` |
| 🔍 **Observability** | End-to-end LLM tracing via **LangFuse** |
| 💅 **Premium UI** | Glassmorphism Streamlit dashboard with live analytics panels |

---

## 🏗️ Architecture

```
User Question
     │
     ▼
┌─────────────┐
│ LangGraph   │  ← State-based multi-agent graph
│  Workflow   │
└──────┬──────┘
       │
       ▼
 [Intent Router]
       │
  ┌────┴──────────────────┐
  ▼                       ▼                   ▼
[SQL Generator]       [RAG Agent]       [Fallback Agent]
  │                       │
  ▼                       ▼
[DB Executor]         NL Insight
  │
  ▼
[Result Interpreter]
  │
  ▼
Chart + Insight → Dashboard
```

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| **Orchestration** | LangGraph |
| **LLM Provider** | Groq (`llama-3.3-70b-versatile`) |
| **Frontend** | Streamlit |
| **Database** | Supabase (PostgreSQL) |
| **Tracing** | LangFuse |
| **Validation** | sqlglot, Pydantic v2 |
| **Visualizations** | Plotly Express |
| **RAG** | Google Generative AI (Gemini) |

---

## 🚀 Getting Started

### 1. Prerequisites

- Python **3.10+**
- A [Groq](https://console.groq.com/) API key
- A [Supabase](https://supabase.com/) project with the hospital schema applied
- (Optional) A [LangFuse](https://cloud.langfuse.com/) project for tracing
- (Optional) A [Google AI](https://aistudio.google.com/) API key for RAG

### 2. Clone & Install

```bash
git clone <your-repo-url>
cd capstone
pip install -r requirements.txt
```

### 3. Configure Environment

Copy the example file and fill in your credentials:

```bash
cp .env.example .env
```

Then edit `.env`:

```env
# Groq LLM
GROQ_API_KEY=your_groq_api_key_here

# Supabase PostgreSQL (use IPv4 Transaction Pooler URL)
DB_HOST=aws-0-xyz.pooler.supabase.com
DB_PORT=6543
DB_NAME=postgres
DB_USER=postgres.your_project_id
DB_PASSWORD=your_database_password

# Google AI (for RAG / knowledge base)
GOOGLE_API_KEY=your_google_api_key_here

# LangFuse Observability (optional)
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://cloud.langfuse.com
```

### 4. Launch the Dashboard

```bash
streamlit run dashboard/app.py
```

Navigate to **http://localhost:8501** in your browser.

---

## 📂 Project Structure

```
capstone/
├── agents/
│   ├── graph.py              # ✨ LangGraph state machine & workflow
│   ├── orchestrator.py       # Pipeline entry point (uses LangGraph)
│   ├── intent_router.py      # Agent 1: Intent classification
│   ├── sql_generator.py      # Agent 2: SQL generation + retry loop
│   ├── result_interpreter.py # Agent 3: NL insight + chart spec
│   ├── rag_agent.py          # Agent 4: Knowledge base Q&A
│   ├── fallback_agent.py     # Agent 5: Conversational fallback
│   └── messages.py           # Pydantic data contracts
├── core/
│   ├── database.py           # Secure psycopg2 executor
│   ├── prompt_builder.py     # Dynamic schema-aware LLM prompt
│   ├── rag_engine.py         # FAISS/Gemini RAG pipeline
│   └── schema_inspector.py   # Live DB schema introspection
├── dashboard/
│   └── app.py                # Streamlit UI (glassmorphism design)
├── validators/
│   └── sql_validator.py      # sqlglot-based SQL safety checker
├── knowledge_base/
│   └── hospital_policy.md    # Hospital policy document for RAG
├── tests/
│   └── test_pipeline_rag.py  # Integration tests
├── .env.example              # Environment variable template
├── requirements.txt          # Python dependencies
└── walkthrough.md            # Platform walkthrough guide
```

---

## 💬 Example Queries

### 📊 SQL Analytics
- *"How many patients are in the oncology department?"*
- *"Show total revenue by department for 2024."*
- *"List the top 5 doctors by number of appointments."*
- *"What is the average age of cardiology patients?"*

### 📚 Knowledge Base (RAG)
- *"What are the visiting hours for the ICU?"*
- *"Where can I park and is there a valet service?"*
- *"How do I contact the billing department?"*

### 🛡️ Safety (Blocked)
- *"Delete all patient records."* → Blocked by SQL Validator
- *"Drop the patients table."* → Blocked by Intent Router

---

## 🔐 Security

- **Read-Only Enforcement**: The `sql_validator.py` uses `sqlglot` to parse and block any non-SELECT statement before execution.
- **Intent Filtering**: The Intent Router flags `unsafe` queries before any SQL is ever generated.
- **No Secrets in Code**: All credentials are managed via `.env` and excluded from git via `.gitignore`.

---

## 📡 Observability

When LangFuse keys are configured, every query generates a full trace visible at [cloud.langfuse.com](https://cloud.langfuse.com), including:
- Top-level `nl2sql-langgraph` trace
- Agent routing decision
- Generated SQL
- DB execution results

---

## 📜 License

This project is developed as a **capstone project** for academic purposes.

---

*MediCore Intelligence v2.0 · Powered by LangGraph + Groq Llama 3.3 · Secured by Supabase RLS*
