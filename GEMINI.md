# GEMINI.md — Production Engineering Rules & Instructions

This file defines the mandatory engineering, security, testing, and AI/Agentic standards for this repository. Follow these rules for all code, configuration, and documentation changes.

---

## 1. Architecture & Code Organization

- **Separation of Concerns:** Keep API routes (`app/api/`), core config/LLM clients (`app/core/`), RAG pipelines (`app/rag/`), agent graphs/tools (`app/agents/`), memory (`app/memory/`), and UI (`ui/`) strictly decoupled.
- **No Business Logic in Routes:** FastAPI route handlers must only validate input, call service/agent functions, and format HTTP/SSE responses.
- **Configuration via Environment:** Use `pydantic-settings` in `app/core/config.py`. Never hardcode API keys, URLs, model names, or thresholds in business logic.
- **Secrets Hygiene:** Never commit `.env`, API keys, tokens, or credentials. Always keep `.env.example` updated with required variable names (and empty/placeholder values).

---

## 2. Python & Code Quality Standards

- **Target Runtime:** Python 3.11+.
- **Strict Typing:** All function signatures, return types, and class attributes must have type annotations. Use `Pydantic v2` models for request/response payloads, tool inputs, and structured LLM outputs.
- **Async First:** Use `async`/`await` for all I/O-bound operations (LLM API calls, vector DB queries, HTTP requests, database access). Never block the event loop with synchronous network calls or `time.sleep()`.
- **Clean & Modular:** Keep functions small and single-purpose with shallow nesting and early returns. Extract shared logic into helpers rather than duplicating code.
- **Linting & Formatting:** Code must pass `ruff check` and `ruff format` cleanly before committing.
- **Documentation:** Add concise docstrings to public modules, classes, and functions explaining purpose and parameters. Comment the *why* for non-obvious decisions, not the *what*.

---

## 3. Gen AI, RAG & Agentic AI Rules

### LLM & Prompting
- **Versioned Prompts:** Store prompts in dedicated template files/modules, never as ad-hoc inline strings inside endpoints.
- **Structured Outputs:** Prefer schema-enforced structured outputs (Pydantic) over fragile regex/string parsing.
- **Timeouts & Retries:** Every LLM/embedding call must have an explicit timeout and bounded retries with exponential backoff for transient rate-limit/network errors.
- **Cost & Token Guardrails:** Enforce `max_tokens` and input-length limits on every request; log token usage and latency.

### RAG (Retrieval-Augmented Generation)
- **Metadata & Citations:** Every ingested chunk must preserve source metadata (`source`, `page`, `section`, `chunk_id`). Answers must cite retrieved sources.
- **No-Hallucination Refusal:** If retrieved context scores fall below the configured relevance threshold or contain no supporting evidence, explicitly state that the information is unavailable rather than guessing.
- **Idempotent Ingestion:** Document ingestion must support deduplication/upserts so re-running ingestion does not create duplicate chunks.

### AI Agents & Multi-Agent Workflows
- **Typed Tool Contracts:** Every agent tool must have a strict Pydantic input schema, clear docstring, and return structured, deterministic output (or a clear, recoverable error string).
- **Bounded Execution:** Always enforce `max_steps` / `recursion_limit` and execution timeouts on agent loops and `LangGraph` workflows to prevent infinite loops and runaway costs.
- **Safe Tooling:**
  - Database tools must enforce read-only permissions and parameterized queries (never raw string-interpolated SQL).
  - Never expose arbitrary shell execution or unrestricted filesystem writes to an agent.
- **Human-in-the-Loop (HITL):** State-changing or external side-effect actions (sending emails/messages, creating/modifying records, issuing refunds) must pause for explicit user approval before execution.

---

## 4. Error Handling, Security & Observability

- **No Silent Failures:** Never use bare `except:` or swallow exceptions silently. Catch specific exceptions, log context, and return clean, non-leaking error responses.
- **Sanitized Errors:** Never expose stack traces, internal file paths, SQL queries, or secret values in API responses.
- **Input & Output Guardrails:** Validate all external inputs (size, type, allowed characters). Redact PII (emails, phone numbers, tokens) from logs and traces.
- **Structured Logging:** Use structured (JSON) logging with a `request_id` / `trace_id` propagated across API, RAG, and agent steps.
- **Observability:** Instrument LLM calls, retrieval results, tool invocations, token counts, and latencies for tracing (e.g., Langfuse / OpenTelemetry / Arize Phoenix).

---

## 5. Testing & Evaluation Standards

- **Unit Tests (`tests/unit/`):**
  - Must be fast, deterministic, and run completely offline by mocking LLM and external API calls.
  - Cover schemas, prompt formatting, chunking logic, tool validation, guardrails, and error paths.
- **Integration Tests (`tests/integration/`):**
  - Test API endpoints, database/vector-store interactions, and SSE streaming end-to-end.
- **AI/RAG Evaluations (`tests/evals/`):**
  - Maintain a versioned Golden Dataset for regression testing retrieval quality (context recall/precision), answer faithfulness, and agent tool-selection accuracy.
- **Test Integrity:** Never delete, skip, or weaken assertions to make a failing test pass. Fix the underlying bug.

---

## 6. Docker, CI/CD & Deployment

- **Container Hygiene:** Use multi-stage `Dockerfile`s, run as a non-root user, and maintain an accurate `.dockerignore` (exclude `.git`, `.venv`, `__pycache__`, `.env`, local data).
- **Health Checks:** Expose `/health` (liveness) and `/ready` (readiness verifying DB/Vector DB connectivity) endpoints.
- **CI Gates:** Every pull request / push must pass linting (`ruff`), unit tests (`pytest`), and container build checks before deployment.
