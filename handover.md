# 🧠 SESSION HANDOVER: CONTINUOUS MEMORY & NEXT STEP

***⚠️ ATTENTION TO ANY AI ASSISTANT READING THIS (HOME OR OFFICE) ⚠️***
**The user is a Laravel developer transitioning into a Full-Stack Python GenAI Developer.**
**DO NOT ask the user to explain their background, setup, or history. Everything is documented here.**

---

## 👤 User Profile & Teaching Rules
1. **Background:** 2.5 years in Laravel (PHP) + 2 months Django. Strong grasp of MVC, migrations, Eloquent, Form Requests, and controllers.
2. **Current Level:** Finished FastAPI fundamentals, async CRUD, modular project refactoring, **GenAI Phases 1, 2, 3, and 4 (Document RAG)**! (~65–70% job-ready for Python + GenAI roles).
3. **Teaching Style:**
   - Speak in **simple, easy English**.
   - Teach **step-by-step**; do NOT give massive code dumps at once.
   - Always use **Laravel analogies** when introducing new concepts.
   - Wait for the user to finish each step before giving the next.
   - **Do NOT modify code or DB automatically without asking** — guide the user to make the changes so they learn.

---

## 🏆 Current Progress & What Has Been Built

### Completed Milestones:
* ✅ **FastAPI & Async:** Virtual environment, Uvicorn, asyncpg + SQLAlchemy async engine, Lifespan auto-table creation, Dependency Injection (`Depends(get_db)`).
* ✅ **Clean Architecture:** `main.py`, `routers/notes.py`, `schemas.py`, `models.py`, `database.py`, hidden `.env` with `python-dotenv`.
* ✅ **Google GenAI Integration:** `gemini-3.8-flash` via `google-genai` SDK using non-blocking async (`ai_client.aio`).
* ✅ **Prompting Mastery:** System Prompts (Pirate mode), Structured Output (Pydantic schema JSON extraction), Few-Shot Prompting (Ticket classifier).
* ✅ **Vector Database & RAG:** PostgreSQL with `pgvector`, 3,072-dimension embeddings (`gemini-embedding-001`), cosine distance search (`<=>`), `/notes/ai/ask-notes` (Semantic Search RAG).
* ✅ **Autonomous AI Agent:** Multi-tool Agent with Async Function Calling (`/notes/ai/autonomus-agent`) with 3 tools:
  1. `get_current_weather(city)` (External tool simulation)
  2. `save_quick_note(title, content)` (Live PostgreSQL insert with vector embedding)
  3. `search_database_notes(keyword)` (PostgreSQL text & title search)
* ✅ **Document RAG ("Chat with PDF"):**
  1. Installed `pypdf` (listed in `requirements.txt`).
  2. Added `DocumentChunk` model in `models.py`.
  3. Built and tested `POST /notes/upload-pdf` and `POST /notes/ask-pdf` in `routers/notes.py`.

---

## 🎯 EXACT NEXT STEP: Module 8 — Production GenAI (Job-Ready Interview Prep)

The user has completed ~65–70% of what is needed for **Remote & Kolkata Python/GenAI developer jobs** and is now starting **Module 8 (the remaining ~30% production & interview skills)**.

### Immediate Next Tasks for the AI to guide the user through (in `pending_tasks.md`):
1. **Task 1 (IN PROGRESS): API Resilience & Retries (`503` / `429` handling)**
   - Use `tenacity` (already installed in `venv` via `google-genai`, no `pip install` needed) with `@retry` + `wait_exponential` + `genai_errors.ServerError` + FastAPI `HTTPException(status_code=503, ...)`.
   - Step-by-step code is ready in `pending_tasks.md` — check if the user already added `generate_with_retry` to `routers/notes.py` on the office PC or needs to add/test it at home.
2. **Task 2: Streaming Responses (SSE)**
   - Use FastAPI `StreamingResponse` + `ai_client.aio.models.generate_content_stream(...)` so AI answers type word-by-word.
3. **Task 3: Overlapping Text Chunking**
   - Split large PDF pages into smaller overlapping character chunks (e.g., 800 chars with 150-char overlap) instead of 1 page = 1 chunk.
4. **Task 4: Chat Memory & Frameworks (Interview Concepts + Practice)**
   - Conversation history in PostgreSQL/Redis + LangChain / LangGraph / Hybrid Search / Reranking concepts.


---

## 🔄 How the User Syncs Between Home & Office

* **When leaving ANY computer:**
  ```powershell
  git add .
  git commit -m "Sync progress"
  git push
  ```
* **When arriving at the other computer:**
  ```powershell
  git pull
  ```
  And simply prompt the AI: **"I pulled the latest code. Read `handover.md` and tell me what is the next step!"**
