# 🛡️ ResolveGuard AI — Autonomous Customer Support & Operations

ResolveGuard AI is an end-to-end **Agentic AI backend** for e-commerce customer support and operations. It combines **Retrieval-Augmented Generation (RAG)**, **PostgreSQL tool calling**, **structured intent & sentiment triage**, and **Human-in-the-Loop (HITL) approvals** powered by **LangGraph** `interrupt()` and persistent checkpointing.

---

## Live Demo

- **Frontend (Streamlit Console):** https://resolveguard-ai.streamlit.app/
- **Backend API (Swagger Docs):** https://resolveguard-ai.onrender.com/docs

> **Note:** Hosted on free-tier infrastructure—first load may take ~30–60s to wake up after inactivity.

---

## Architecture Overview

```text
    Customer / Admin (Streamlit Dashboard)
                    │
                    ▼
             FastAPI REST Layer
                    │
                    ▼
         LangGraph Stateful Workflow
      ┌──────────────────────────────────────────────────────────┐
      │ 1. Analyze Node (Groq LLM: Intent + Sentiment + Urgency) │
      │    └── Auto-escalate high-urgency → Tickets Table        │
      │                                                          │
      │ 2. Conditional Router                                    │
      │    ├── policy_rag     → ChromaDB (Gemini embeddings)     │
      │    ├── order_status   → PostgreSQL + Delivery ETA engine │
      │    ├── update_address → LLM extraction + DB update       │
      │    ├── cancel_order   → DB update (pending orders only)  │
      │    └── refund         → ≤ ₹2,000: Auto-approve           │
      │                       → > ₹2,000: LangGraph interrupt()  │
      │                         (paused in PostgresSaver until   │
      │                          Admin clicks Approve / Reject)  │
      └──────────────────────────────────────────────────────────┘
                    │
                    ▼
          PostgreSQL (Neon) — Orders, Users, Products,
          RefundRequests, Tickets, ChatHistory, AuditLogs
```

---

## Key Features

- **RAG Policy Grounding:** ChromaDB vector store indexing e-commerce policy documents from `knowledge_base/` using Google Gemini `gemini-embedding-001` embeddings (`langchain-google-genai`). The vector index (`chroma_db/`) is generated automatically at runtime and excluded from Git.
- **Structured Triage:** Groq-hosted LLM classifies intent (`policy_question`, `order_status`, `update_address`, `cancel_order`, `refund_request`, `general_chat`) and scores sentiment/urgency.
- **Safe Tool Calling:** Automates order tracking (with dynamic metro vs. standard delivery ETA calculation), address updates, and cancellations directly in PostgreSQL.
- **Human-in-the-Loop Refunds:** Refunds **≤ ₹2,000** are auto-approved; refunds **> ₹2,000** pause graph execution via LangGraph `interrupt()`, persist state via `PostgresSaver`, and resume seamlessly once an admin approves or rejects.
- **Persistent Sync & Observability:** Every tool call, AI decision, and human approval is logged in `audit_logs`. Chat history is persisted in PostgreSQL (with a `DELETE` endpoint for clearing history) so admin decisions immediately appear in the customer's view.
- **Dual-View Dashboard:** SaaS-styled Streamlit console with Customer Support (order cards, customer switcher, shop/place-order flow, live chat) and Admin Operations (pending approvals queue, escalated tickets, audit logs).

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Backend API** | FastAPI, Pydantic, Uvicorn |
| **Agent Orchestration** | LangGraph (`StateGraph`, `interrupt()`, `PostgresSaver`) |
| **LLM & Triage** | Groq API (provider-agnostic wrapper) |
| **RAG / Vector DB** | ChromaDB, Google Gemini `gemini-embedding-001` (`langchain-google-genai`) |
| **Database** | PostgreSQL (Neon), SQLAlchemy, `psycopg` |
| **Frontend Console** | Streamlit (custom CSS, KPI cards, dual-view layout) |
| **Deployment** | Render (Backend API) & Streamlit Community Cloud (Frontend) |

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Health check & active LLM provider |
| `GET` | `/users` | List customers and admins |
| `GET` | `/products` | List seeded product catalog |
| `GET` | `/orders` | List orders (optionally filtered by `user_id`) |
| `POST` | `/orders` | Place a new order in PostgreSQL |
| `POST` | `/chat` | Run the LangGraph support workflow |
| `GET` | `/chat/{user_id}` | Fetch persistent chat history (includes admin updates) |
| `DELETE` | `/chat/{user_id}` | Permanently clear a customer's chat history |
| `GET` | `/approvals/pending` | List refunds paused by LangGraph `interrupt()` |
| `POST` | `/approvals/{thread_id}/decision` | Resume paused graph with `approved` / `rejected` |
| `GET` | `/tickets` | List auto-escalated support tickets |
| `GET` | `/audit-logs` | List observability audit events |

---

## Local Setup

1. **Clone the repository**

   ```bash
   git clone [https://github.com/MTejaswini02/resolveguard-ai.git](https://github.com/MTejaswini02/resolveguard-ai.git)
   cd resolveguard-ai
   ```

2. **Create a virtual environment & install dependencies**

   ```bash
   python -m venv venv
   venv\Scripts\activate   # On macOS/Linux: source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure environment variables**

   Create a `.env` file in the root directory:

   ```env
   DATABASE_URL=postgresql://postgres:<password>@localhost:5432/resolveguard_db
   LANGGRAPH_DB_URL=postgresql://postgres:<password>@localhost:5432/resolveguard_db
   GROQ_API_KEY=your_groq_api_key
   GEMINI_API_KEY=your_gemini_api_key
   LLM_PROVIDER=groq
   AUTO_REFUND_LIMIT_INR=2000
   ```

   > **Note:** `chroma_db/` is excluded via `.gitignore` and is automatically created from `knowledge_base/` using `gemini-embedding-001` on the first RAG query.

4. **Seed the database**

   ```bash
   python -m backend.database.seed
   ```

5. **Run the FastAPI backend**

   ```bash
   uvicorn backend.main:app --reload
   ```

   Interactive API docs: http://127.0.0.1:8000/docs

6. **Run the Streamlit dashboard** (in a second terminal)

   ```bash
   streamlit run frontend/app.py
   ```

   Dashboard: http://localhost:8501