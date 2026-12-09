# End-to-End Roadmap: Gen AI, RAG, AI Agents & Agentic AI

> **Goal:** Learn **Gen AI -> RAG -> AI Agent -> Agentic AI** in minimum time (**4 weeks / ~45–60 hours**) by building **one progressive, production-grade project** from local development to automated testing/evaluation to cloud deployment.

---

## 1. The Core Strategy: 1 Progressive Project Instead of 5 Toy Demos

Most learners waste weeks building disconnected scripts. Instead, build **one evolving system** where each week adds a new architectural layer on top of the previous one:

### Recommended Capstone Project: **OpsMind — Autonomous Knowledge & Action Copilot**
An enterprise-style assistant that:
1. **Gen AI:** Chats with streaming responses, extracts structured JSON (tickets, summaries, action items), and routes requests.
2. **RAG:** Ingests company docs (PDFs, Markdown, runbooks, policies) and answers questions with **verifiable citations** and low hallucination.
3. **AI Agent:** Uses real tools (SQL database lookup, Jira/GitHub-style mock API, email/Slack webhook, web search, calculator) with memory and error recovery.
4. **Agentic AI:** Runs a **multi-agent workflow** (Planner -> Researcher -> Executor -> Critic/Verifier) with **Human-in-the-Loop (HITL)** approval before high-risk actions (e.g., sending an email or updating a record).

### Alternative Domain Ideas (Same Architecture, Different Skin)
If you prefer another domain, keep the exact same 4-phase roadmap and swap the data/tools:
- **FinResearch Agent:** Ingests 10-K filings/PDFs (RAG) + fetches live stock/news APIs (Agent) + generates & critiques investment memos (Agentic AI).
- **SupportFlow Copilot:** Ingests product docs/FAQs (RAG) + checks order DB & issues refunds with approval (Agent + Agentic AI).
- **DevOnboarder:** Indexes a codebase & architecture docs (RAG) + runs git/test tools (Agent) + plans & reviews bug-fix PRs (Agentic AI).

---

## 2. Concept Map: How the 4 Layers Differ

| Layer | Core Question It Solves | Key Concepts You Will Master |
| :--- | :--- | :--- |
| **1. Gen AI** | *How do we control an LLM reliably?* | Prompting, system instructions, streaming (SSE), structured outputs (JSON/Pydantic), temperature, token/cost limits |
| **2. RAG** | *How do we ground the LLM in private/fresh data?* | Document parsing, chunking strategies, embeddings, vector DB, hybrid search (BM25 + semantic), reranking, citations |
| **3. AI Agent** | *How does an LLM take actions in the world?* | Tool/function calling, ReAct loop (Reason -> Act -> Observe), short-term & long-term memory, retries/fallbacks |
| **4. Agentic AI** | *How do multiple autonomous steps/agents collaborate safely?* | State machines/graphs (cycles, branching), multi-agent roles (Planner, Worker, Critic), reflection, HITL approval, guardrails |

---

## 3. Minimal, Production-Ready Tech Stack

Stick to **one tool per layer** to avoid tutorial paralysis:

- **Language & Backend:** Python 3.11+, `FastAPI`, `Pydantic v2`, `uv` (or `pip`)
- **LLM Access:** OpenAI / Gemini / Anthropic SDK (or `LiteLLM` for unified multi-provider switching)
- **Agent & Workflow Orchestration:** `LangGraph` (best for explicit state, cycles, HITL, and production control)
- **Database & Vector Store:** `PostgreSQL` + `pgvector` (unified database for relational data, vector embeddings, full-text `tsvector` hybrid search, and agent memory/checkpoints)
- **Document Parsing:** `PyMuPDF` (`fitz`) or `Docling` / `Unstructured`
- **Frontend UI:** `React` (Vite + TypeScript + Tailwind CSS) with SSE streaming, citation drawer, and HITL approval controls
- **Testing & Evals:** `pytest` (unit/integration) + `Ragas` or `DeepEval` (RAG & agent evaluation)
- **Observability:** `Langfuse` (open-source, self-hostable via Docker) or `Arize Phoenix`
- **Deployment & CI/CD:** `Docker` + `Docker Compose` -> `GitHub Actions` -> `Render` / `Railway` / `Google Cloud Run`

---

## 4. Target Repository Structure

```text
opsmind/
├── app/
│   ├── api/                # FastAPI routes (chat, ingest, approve, health)
│   ├── core/               # Config, logging, LLM client, guardrails
│   ├── rag/                # Loaders, chunking, embeddings, pgvector hybrid search, reranker
│   ├── agents/             # Tools, single agent, multi-agent LangGraph
│   ├── memory/             # Session & long-term state (PostgreSQL / LangGraph checkpointer)
│   └── main.py             # FastAPI entrypoint
├── ui/                     # React (Vite + TypeScript) frontend
├── tests/
│   ├── unit/               # Fast deterministic tests (mocked LLMs)
│   ├── integration/        # API + PostgreSQL/pgvector tests
│   └── evals/              # Golden dataset + Ragas/DeepEval scripts
├── data/                   # Sample PDFs, runbooks, seed SQL scripts
├── .github/workflows/      # CI/CD: lint -> test -> eval -> deploy
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── .env.example
```

---

## 5. Week-by-Week End-to-End Roadmap (4 Weeks)

### Phase 0: Setup & Foundations (Days 1–2)
**Goal:** Working local environment, clean repo, first LLM call.
- Initialize Python project with `uv` or `venv`, `pyproject.toml`, `.env`, and `pre-commit` (`ruff`).
- Set up `FastAPI` with `/health` endpoint.
- Build an LLM wrapper supporting **streaming** and **structured JSON output** (via Pydantic).
- **Checkpoint:** `curl` to `/chat` streams tokens; `/extract` returns validated JSON.

---

### Phase 1: Gen AI Core (Week 1)
**Goal:** Production-grade LLM service (not just a prompt script).
- **Build:**
  - Prompt versioning (keep prompts in YAML/Python templates, not hardcoded strings).
  - Structured output pipeline (e.g., classify user intent: `qa`, `action`, `chitchat` + extract entities).
  - Token counting, latency logging, and basic cost tracking per request.
  - Minimal `React` (Vite + TypeScript) chat UI connected to FastAPI SSE streaming.
- **Test:**
  - `pytest` unit tests mocking the LLM client to verify schema validation, error handling, and fallback behavior.

---

### Phase 2: Production RAG (Week 2)
**Goal:** Grounded Q&A over private documents with citations and zero-hallucination guardrails.
- **Build:**
  - **Ingestion Pipeline:** Load PDFs/Markdown -> clean text -> recursive/semantic chunking (e.g., 400–600 tokens, 10–15% overlap) -> attach metadata (`source`, `page`, `section`, `updated_at`).
  - **Vector Store & Hybrid Search:** Spin up `PostgreSQL` with `pgvector` via `docker-compose.yml`; store chunk embeddings (`vector`) alongside `tsvector` full-text index for hybrid search (Reciprocal Rank Fusion).
  - **Retrieval + Reranking:** Retrieve top-20 -> rerank to top-5 (using a cross-encoder or Cohere/BGE reranker) -> inject into prompt with strict citation instructions (`[doc_name, p.X]`).
  - **Refusal Rule:** If retrieval score is below threshold, respond *"I don't have enough information in the provided docs."*
- **Test & Evaluate:**
  - Create a **Golden Dataset** (20–30 real questions + expected source chunks + reference answers in JSON).
  - Run `Ragas` / `DeepEval` to measure:
    - **Context Recall & Precision** (did retrieval find the right chunks?)
    - **Faithfulness** (is the answer strictly supported by retrieved context?)
    - **Answer Relevance** (did it actually answer the user?)

---

### Phase 3: AI Agent — Tools & Memory (Week 3)
**Goal:** Turn the passive Q&A bot into an agent that can query live systems and take actions.
- **Build:**
  - **Tools (3–5 clean, typed tools):**
    1. `search_knowledge_base(query)` — wraps your Phase 2 RAG pipeline as a tool.
    2. `query_database(sql_or_params)` — read-only lookup on `PostgreSQL` (e.g., users, orders, tickets) using parameterized queries.
    3. `create_ticket(title, priority, summary)` — writes to `PostgreSQL` or mock Jira API.
    4. `send_notification(channel, message)` — mock Slack/Email webhook.
  - **Agent Loop:** Implement a ReAct / tool-calling loop with max-iteration guard (`max_steps=8`) and graceful tool-error handling (feed errors back to LLM so it can self-correct).
  - **Memory:**
    - Short-term: conversation history & LangGraph state per `session_id` (stored in `PostgreSQL`).
    - Long-term: user preferences or past resolved issues stored in `PostgreSQL` (`pgvector`).
- **Test:**
  - Unit test every tool independently.
  - **Trajectory Testing:** Verify that given prompt X, the agent selects the expected tool(s) with valid arguments.

---

### Phase 4: Agentic AI, Hardening & Deployment (Week 4)
**Goal:** Multi-agent orchestration, safety guardrails, observability, and live cloud deployment.

#### A. Agentic AI Workflow (`LangGraph`)
Build a stateful graph with 4 specialized nodes:
1. **Planner / Router:** Breaks a complex request into steps (e.g., *"Check user's order status, look up refund policy, and draft a refund ticket"*).
2. **Researcher Agent:** Uses RAG + DB tools to gather facts.
3. **Executor Agent:** Prepares/executes state-changing tools (`create_ticket`, `send_notification`).
4. **Critic / Verifier Node:** Checks if the output actually satisfies the user request and follows policy; loops back to Researcher/Executor if incomplete (max 2 retries).
- **Human-in-the-Loop (HITL):** Pause graph execution (`interrupt_before=["executor"]`) when a high-risk action is requested; the `React` UI renders *"Approve / Reject"* action cards and resumes state via `/approve`.

#### B. Guardrails & Observability
- **Guardrails:** Input length limits, basic prompt-injection checks, PII redaction in logs, strict read-only SQL validation, rate limiting.
- **Tracing:** Instrument with **Langfuse** or **Arize Phoenix** so every LLM call, retrieved chunk, tool call, latency, and token cost is visible in a trace UI.

#### C. End-to-End Testing & CI/CD
- **GitHub Actions workflow (`.github/workflows/ci.yml`):**
  1. Lint & format check (`ruff`).
  2. Run deterministic `pytest` suite (unit + API integration tests).
  3. Run automated **Eval Gate** on a small subset of golden cases (fail build if faithfulness or tool accuracy drops below threshold, e.g., `< 0.80`).
  4. Build & push Docker image.

#### D. Deployment
- Containerize backend (`FastAPI`) + frontend (`React` served via Nginx or static build) + `PostgreSQL (pgvector)` using `docker-compose.yml`.
- Deploy to cloud:
  - **Option A (Simplest):** `Railway` or `Render` (managed Docker + PostgreSQL with `pgvector` + React static site).
  - **Option B (Industry Standard):** `Google Cloud Run` (FastAPI) + `Cloud SQL` / `Supabase` (`pgvector`) + `Vercel` / `Cloudflare Pages` (`React` UI).
- Verify live deployment with smoke tests (`/health`, `/ingest`, `/chat`, `/approve`).

---

## 6. "Definition of Done" Checklist

You have truly learned the full stack end-to-end when you can check all of these off:
- [ ] **Dev:** Streaming FastAPI backend + React (TypeScript) UI + modular RAG + multi-agent LangGraph with HITL.
- [ ] **Data:** Hybrid search + reranking + citations + refusal when context is missing.
- [ ] **Testing:** `pytest` suite passes without calling real paid APIs in unit tests; Golden Eval dataset measures RAG & Agent quality.
- [ ] **Observability:** You can inspect full request traces (tokens, latency, tool calls, retrieved chunks) in Langfuse/Phoenix.
- [ ] **Deployment:** App runs cleanly via `docker compose up` and is live on a public URL with CI/CD running on every push.

---

## 7. Quick-Start Next Step (Today)

1. Pick your **LLM provider** (e.g., Gemini API or OpenAI API) and get an API key.
2. Create the folder skeleton above inside this repo (`d:\Pravin\Projects\ai-learning-end-to-end`).
3. Start **Phase 0**: set up `pyproject.toml`, `FastAPI`, and your first streaming `/chat` endpoint.
