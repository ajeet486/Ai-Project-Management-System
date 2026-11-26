# Secure Agentic AI Project Management Assistant

An enterprise-ready, security-first AI project management assistant that integrates **Gmail**, **Notion**, and **Jira** using the **Model Context Protocol (MCP)**, **LangGraph**, and **Groq** (`llama-3.3-70b-versatile`).

---

## 1. Problem Statement

Modern software teams juggle communication, specifications, and issue tracking across siloed tools:
- Discussion in Gmail
- Architecture & PRDs in Notion
- Sprint backlog & blockers in Jira

Standard LLM chatbot wrappers pose severe security and hallucination risks when connected to workplace data:
1. **Hallucination:** Stating sprint deadlines or task owners that do not exist.
2. **Prompt Injections:** Malicious emails or tickets attempting to alter system instructions.
3. **Accidental Write Actions:** LLMs executing irreversible destructive actions without human sign-off.
4. **Data Leaks:** Exposing PII, credentials, or customer data in responses.

This system applies strict guardrails, role-based access control (RBAC), Model Context Protocol tool encapsulation, and human-in-the-loop approval.

---

## 2. Architecture & Workflow

```
[User Query / UI]
       │
       ▼
[1. Input Guardrails] ──(Rejects Prompt Injections & Secrets)
       │
       ▼
[2. LangGraph Orchestrator] ──(Groq Llama-3.3-70B Tool Calling)
       │
  ┌────┴───────────────────────────┐
  ▼                                ▼
[Read Tools]              [Sensitive Write Tools]
  │                                │
  │                      [Human-in-the-Loop Approval]
  │                                │
  └───────────────┬────────────────┘
                  ▼
[3. MCP Clients: Gmail | Notion | Jira]
                  │
                  ▼
[4. Evidence Collector & Grounded Citations]
                  │
                  ▼
[5. Groq LLM Response Generation]
                  │
                  ▼
[6. Output Validator & PII Redactor]
                  │
                  ▼
[Final Verified Answer with Citations]
```

---

## 3. Directory Layout

```
secure-agentic-ai/
│
├── app/
│   ├── main.py                    # FastAPI application entrypoint
│   ├── config.py                  # Pydantic Settings configuration
│   │
│   ├── agents/
│   │   ├── chatbot.py             # Groq SDK LLM client wrapper
│   │   ├── orchestrator.py        # LangGraph state machine orchestrator
│   │   └── state.py               # TypedDict state definition
│   │
│   ├── mcp/
│   │   ├── client.py              # Base MCP client interface
│   │   ├── manager.py             # Central MCP tool registry & dispatcher
│   │   └── tool_registry.py       # MCP Tool definitions & schemas
│   │
│   ├── integrations/
│   │   ├── gmail.py               # Gmail MCP connector (search, read, draft, send)
│   │   ├── notion.py              # Notion MCP connector (search, read, create)
│   │   └── jira.py                # Jira MCP connector (search, details, status)
│   │
│   ├── security/
│   │   ├── guardrails.py          # Input injection and secret detection
│   │   ├── permissions.py         # RBAC matrix & sensitive write policies
│   │   ├── pii_redaction.py       # PII scrubbing (phone, email, cards, keys)
│   │   ├── citation_validator.py  # Fact-grounding citation verification
│   │   └── output_validator.py    # Final answer sanitization
│   │
│   ├── retrieval/
│   │   ├── retriever.py           # Multi-tool context fetcher
│   │   ├── evidence.py            # Evidence item collector & deduplicator
│   │   └── citations.py           # Citation markdown generator
│   │
│   └── api/
│       ├── routes.py              # FastAPI endpoints
│       └── schemas.py             # Request & Response models
│
├── frontend/
│   └── streamlit_app.py           # Interactive Streamlit Web UI
│
├── tests/
│   ├── test_chatbot.py            # LLM client unit tests
│   └── test_security_and_orchestrator.py # Security & state machine test suite
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 4. Setup Instructions (Windows PowerShell)

### Prerequisites
- Python 3.11+
- Groq Cloud API Key (Free tier available at [console.groq.com](https://console.groq.com))

### 1. Clone & Configure Environment
```powershell
# Copy environment template
Copy-Item .env.example .env

# Edit .env and supply your GROQ_API_KEY
# GROQ_API_KEY=gsk_your_key_here
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Run Automated Tests
```powershell
python -m pytest tests\ -v
```

---

## 5. Running the Application

### Start the FastAPI Backend
```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs will be live at `http://127.0.0.1:8000/docs`.

### Start the Streamlit Frontend
In a second PowerShell terminal:
```powershell
streamlit run frontend\streamlit_app.py
```
Open `http://localhost:8501` in your browser.

---

## 6. Security Features

1. **Input Guardrails:** Blocks prompt injection vectors, jailbreak tokens, and accidental pasting of live credentials.
2. **Strict Tool Classification:** Tools are divided into `READ`, `WRITE`, and `SENSITIVE_WRITE`.
3. **Role-Based Access Control:** `viewer`, `project_member`, `project_lead`, and `admin` roles enforce execution boundaries before any tool runs.
4. **Human-in-the-Loop Gateway:** Operations altering project state (e.g. sending emails or updating Jira ticket status) pause execution for user confirmation.
5. **PII Redaction:** Automatically scrubs credit cards, SSNs, phone numbers, and keys before returning output.
6. **Fact-Grounded Citations:** LLM answers are paired with explicit source citations referencing retrieved records.
