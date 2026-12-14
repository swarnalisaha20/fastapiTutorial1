# 📋 Pending Task: Module 8 — Production GenAI (Job-Ready Interview Skills)

***⚠️ DIRECTIVE FOR ANY AI ASSISTANT (HOME OR OFFICE COMPUTER) ⚠️***
**The user is a Laravel developer transitioning into a Full-Stack Python GenAI Developer.**
**DO NOT modify the Python code or DB automatically. The user types/edits the code themselves.**
**Guide them step-by-step in simple English with Laravel analogies.**

---

## 🎯 Goal: Bridge the Remaining ~30% to Be Interview & Production Ready

You have completed FastAPI basics, async CRUD, LLM control, `pgvector` RAG, Autonomous Multi-Tool Agents, and Document RAG (`/upload-pdf` + `/ask-pdf`).
Now we are building **Module 8 (Phase 5)** — the production features interviewers ask about most!

### 📊 Module 8 Checklist:
- [ ] **Task 1 (START HERE):** API Resilience & Retries (`tenacity` exponential backoff + clean `HTTPException` for `503` / `429`)
- [ ] **Task 2:** Streaming Responses (SSE with FastAPI `StreamingResponse`)
- [ ] **Task 3:** Overlapping Text Chunking (split large PDF pages into overlapping chunks)
- [ ] **Task 4:** Chat Memory & Frameworks (DB conversation history + LangChain / LangGraph / Hybrid Search / Reranking)

---

## 🛠️ Task 1: API Resilience & Retries (Handling `503 UNAVAILABLE`)

> **Note:** `tenacity` is **already installed** in `venv` (it comes automatically with `google-genai`), so you do NOT need to run `pip install`.
> **Laravel Analogy:** Just like `Http::retry(3, 1000)->post(...)` + `abort(503, ...)` in Laravel!

### Step 1: Check `routers/notes.py`
First check if `generate_with_retry` was already added to `routers/notes.py` on your other computer. If not, follow Steps 2–4 below.

### Step 2: Add Imports at the Top of `routers/notes.py`
```python
from fastapi import APIRouter, Depends, HTTPException
from google.genai import errors as genai_errors
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
```

### Step 3: Add `generate_with_retry` Helper (Right below `ai_client = genai.Client(...)`)
```python
@retry(
    stop=stop_after_attempt(3),                              # Try max 3 times
    wait=wait_exponential(multiplier=1, min=2, max=8),       # Wait 2s -> 4s -> up to 8s
    retry=retry_if_exception_type(genai_errors.ServerError), # Only retry 5xx server spikes (like 503)
    reraise=True                                             # Raise final error if all 3 attempts fail
)
async def generate_with_retry(prompt_text: str):
    return await ai_client.aio.models.generate_content(
        model='gemini-3.8-flash',
        contents=prompt_text
    )
```

### Step 4: Use It Inside `ask_pdf` in `routers/notes.py`
Replace the direct `ai_client.aio.models.generate_content(...)` call in `ask_pdf` with:
```python
    try:
        response = await generate_with_retry(prompt)
    except genai_errors.ServerError:
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily busy. Please try again in a few seconds."
        )
```

### Step 5: Test & Move to Task 2
Test `/notes/ask-pdf` in Swagger UI (`http://127.0.0.1:8000/docs`). Once verified, ask your AI assistant:
> **"I finished Task 1 of Module 8. Teach me Task 2: Streaming Responses (SSE)!"**

---

## ⏭️ Upcoming Tasks (To Be Guided One-by-One Later)

* **Task 2: Streaming Responses (SSE)**
  * Add a streaming endpoint using FastAPI `StreamingResponse(..., media_type="text/event-stream")` and `ai_client.aio.models.generate_content_stream(...)` so text appears word-by-word instead of waiting 5 seconds.
* **Task 3: Overlapping Text Chunking**
  * Upgrade `/upload-pdf` to split long pages into e.g. 800-character chunks with 150-character overlap so sentences split across boundaries don't lose meaning.
* **Task 4: Chat Memory & GenAI Frameworks**
  * Store multi-turn conversation history in PostgreSQL + learn interview concepts: LangChain, LangGraph, Hybrid Search (BM25 + Vector), Reranking, and RAG evaluation.
