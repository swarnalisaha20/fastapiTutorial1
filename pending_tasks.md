# 📋 Pending Task: Final Job-Ready Agenda (Home Computer)

***⚠️ DIRECTIVE FOR ANY AI ASSISTANT (HOME OR OFFICE COMPUTER) ⚠️***
**The user is a Laravel developer transitioning into a Full-Stack Python GenAI Developer.**
**DO NOT modify the Python code or DB automatically. Guide them step-by-step in simple English with Laravel analogies.**

---

## ✅ Completed So Far
- [x] **Modules 1–7:** FastAPI, Async PostgreSQL CRUD, Refactoring, LLM Control, `pgvector` RAG, Autonomous Agent, Document RAG (Chat with PDF).
- [x] **Module 8:** Retries (`tenacity`), Streaming (`StreamingResponse`), Overlapping Chunking & Carry-Over Buffer, Persistent Chat Memory (`/ai/memory-chat`), **Hybrid Search + RRF** (`/ai/hybrid-search`), `interview_questions.md`, and **Mock Interview Round 1 (~8/10)**.

---

## 📅 Remaining Job-Ready Agenda

### ⏳ Phase A: Mini LangGraph Workflow (START HERE AT HOME!)
- [ ] **Step 1:** Install `langgraph` in `venv`:
  ```powershell
  pip install langgraph
  ```
- [ ] **Step 2:** Build a small stateful 2-step LangGraph agent (`State` ➔ `Nodes` ➔ `Conditional Edge`: e.g., Search Notes ➔ Check if found ➔ Retry with broader query or Answer).
  *(Note: Also update `requirements.txt` after installing `langgraph`!)*

### 🔮 Phase B: Production & Portfolio Polish
- [ ] **Automated API Tests (`pytest`):** Write 2–3 basic FastAPI tests (like Laravel Feature Tests).
- [ ] **Dockerize App (`Dockerfile`):** Add a simple `Dockerfile` for FastAPI deployment.
- [ ] **Professional `README.md`:** Document architecture, tech stack, endpoints, and setup for recruiters on GitHub.

### 🔮 Phase C: Final Interview Prep
- [ ] **Python Core Quick Revision:** List comprehensions, decorators (`@retry`), generators (`yield`), `async/await` (ASGI event loop), Pydantic.
- [ ] **GenAI System Design Basics:** Redis caching for LLM responses, token cost optimization, rate limiting, guardrails.
- [ ] **Final Mock Interview & Resume Polish.**
