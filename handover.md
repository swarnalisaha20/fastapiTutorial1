# 🧠 SESSION HANDOVER: CONTINUOUS MEMORY & NEXT STEP

***⚠️ ATTENTION TO ANY AI ASSISTANT READING THIS (HOME OR OFFICE) ⚠️***
**The user is a Laravel developer transitioning into a Full-Stack Python GenAI Developer.**
**DO NOT ask the user to explain their background, setup, or history. Everything is documented here.**

---

## 👤 User Profile & Teaching Rules
1. **Background:** 2.5 years in Laravel (PHP) + 2 months Django. Strong grasp of MVC, migrations, Eloquent, Form Requests, and controllers.
2. **Current Level:** Finished FastAPI fundamentals, async CRUD, modular project refactoring, and **GenAI Phases 1, 2, and 3**!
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
* ✅ **Document RAG Code Written:**
  1. Installed `pypdf` (listed in `requirements.txt`).
  2. Added `DocumentChunk` model in `models.py`.
  3. Added `POST /notes/upload-pdf` and `POST /notes/ask-pdf` in `routers/notes.py`.

---

## 🎯 EXACT NEXT STEP: Test Document RAG (`/upload-pdf` & `/ask-pdf`)

The user has decided to prepare for **Remote & Kolkata Python/GenAI developer jobs**.
The single most requested skill in interviews right now is **Document RAG (Chat with PDF)**.

### Immediate Next Tasks for the AI to guide the user through:
See `pending_tasks.md` for the ready-to-use 3-page sample PDF text and 6 test cases!
1. **Fix 1-line typo in `routers/notes.py` (line 117):** Change `content=prompt` ➔ `contents=prompt` inside `ask_pdf`.
2. **Check `database.py` password:** Ensure the PostgreSQL password on the current machine matches line 7 of `database.py`.
3. **Test in Swagger UI (`http://127.0.0.1:8000/docs`):** Upload the 3-page sample PDF via `POST /notes/upload-pdf` and run the 6 test cases (exact match, semantic search, multi-fact, and negative/hallucination check) on `POST /notes/ask-pdf`.
4. **Next Learning Module (Job-Ready Production GenAI):**
   - Streaming Responses (`StreamingResponse` / SSE)
   - Retry & Backoff logic for API `503` spikes (`tenacity`)
   - Overlapping text chunking for large PDFs & LangGraph / Hybrid Search concepts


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
