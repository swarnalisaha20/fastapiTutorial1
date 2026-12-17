# Master Learning Roadmap & Context for AI Assistant

***⚠️ IMPORTANT DIRECTIVE FOR AI ON ANY COMPUTER ⚠️***
**The user is a Laravel developer transitioning into a professional GenAI Developer using FastAPI + PostgreSQL + LLMs. You MUST follow these rules:**
1. Always teach **step-by-step** in **small, easy English**.
2. Frequently use **Laravel analogies** (Eloquent, Migrations, Form Requests, Controllers) to explain new Python/FastAPI concepts.
3. Stop and wait for the user to complete each step before giving the next one.
4. **Current Status:** The user has completed **Modules 1–8** (FastAPI, Async PostgreSQL CRUD, Refactoring, LLM Control, Vector RAG, Autonomous Multi-Tool Agent, Document RAG with PDF, and Production GenAI: Retries, Streaming SSE, Chunking, Persistent Chat Memory, and Interview Concepts).
5. **Resume point:** Ready for **Mock Technical Interviews**, portfolio polish (`README.md` / Dockerfile), or optional hands-on LangGraph / Hybrid Search practice! See `interview_questions.md` and `fastapi_cheatsheet.md` for revision.

---

## 🧭 Master Progress Tracker

### ✅ Module 1: FastAPI Fundamentals
- [x] Create virtual environment and install FastAPI/Uvicorn
- [x] Basic routing (`@app.get("/")`)
- [x] Pydantic data validation (`BaseModel`)
- [x] Swagger auto-documentation (`/docs`)

### ✅ Module 2: PostgreSQL Database & CRUD
- [x] Connect async database (`asyncpg` + `SQLAlchemy`)
- [x] Create database models (`models.py`)
- [x] Auto-table creation with modern `lifespan` event
- [x] Full CRUD operations (Create, Read all, Read by ID, Update, Delete)
- [x] Database dependency injection with `Depends(get_db)`

### ✅ Module 3: Production Project Refactoring
- [x] Separate Pydantic schemas into `schemas.py`
- [x] Separate endpoints into `routers/notes.py` using `APIRouter`
- [x] Secure API keys using `.env` and `python-dotenv`
- [x] Clean, scalable architecture matching real-world company standards

### ✅ Module 4: GenAI Phase 1 (LLM Control)
- [x] Connect Google Gemini API (`gemini-3.8-flash`)
- [x] System Prompts / Instructions (giving AI roles & personalities)
- [x] Structured Output (forcing AI to return valid Pydantic JSON)
- [x] Few-Shot Prompting (training the model with input/output examples)

---

### ✅ Module 5: GenAI Phase 2 (RAG & Embeddings)
- [x] **Task 1:** Test text embeddings using `gemini-embedding-001` (Route: `POST /notes/ai/embed`)
- [x] **Task 2:** Install `pgvector` in PostgreSQL (`CREATE EXTENSION vector;`) and in Python (`pip install pgvector`)
- [x] **Task 3:** Add vector column to `models.py` and store embeddings in PostgreSQL
- [x] **Task 4:** Build "Semantic Search / Chat with My Notes" (Full RAG endpoint)

---

### ✅ Module 6: GenAI Phase 3 (AI Agents & Function Calling)
- [x] Understand Function Calling / Tools
- [x] Create Python tools the AI can execute autonomously (`get_current_weather`)
- [x] Build a fully autonomous GenAI Assistant with async multi-tool calling (`ai_client.aio.chats.create`)

---

### ✅ Module 7: GenAI Phase 4 (Document RAG — Chat with PDF)
- [x] Install `pypdf` and create `DocumentChunk` model (`models.py`)
- [x] Build `POST /notes/upload-pdf` (in-memory parsing with `io.BytesIO` + async embedding)
- [x] Build `POST /notes/ask-pdf` (vector retrieval on PDF chunks + grounded response)
- [x] Fix `contents=prompt` typo in `routers/notes.py` and test PDF Document RAG in Swagger UI

---

### ✅ Module 8: Production GenAI (Job-Ready Interview Prep)
- [x] **Task 1: API Resilience & Retries** (`tenacity` exponential backoff + clean `HTTPException` for `503` / `429` errors)
- [x] **Task 2: Streaming Responses (SSE)** (FastAPI `StreamingResponse` + `yield` so AI types word-by-word)
- [x] **Task 3: Overlapping Text Chunking** (Fixed-size overlapping chunks & carry-over buffer for large PDFs)
- [x] **Task 4: Chat Memory & Frameworks** (PostgreSQL `chat_messages` memory + LangChain / LangGraph / Hybrid Search / Reranking / RAGAS in `interview_questions.md`)


