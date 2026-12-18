# 🎯 Python + FastAPI + GenAI Interview Questions & Answers

> **Quick Revision Guide** based on your actual project (`FastAPI` + `PostgreSQL/pgvector` + `Google Gemini`).

---

## 1. FastAPI & Async Architecture

### Q1. Why did you use `ai_client.aio` instead of regular `ai_client` in FastAPI?
* **Answer:** FastAPI runs on an async ASGI event loop. Calling the synchronous Gemini client inside an `async def` route blocks the entire server thread while waiting for Google's API (3–5 seconds). Using `ai_client.aio` with `await` keeps the pipeline **end-to-end non-blocking** (`FastAPI -> Async Gemini -> asyncpg PostgreSQL`), allowing one worker to serve many users concurrently.



#Note:FastAPI runs on an async ASGI event loop means? what is async ASGI event loop?
Imagine 1 waiter (your Python process) serving 10 users:

Without an Event Loop (Blocking): Waiter takes User 1's order, stands completely frozen for 4 seconds waiting for Gemini to reply, and ignores Users 2–10.
With an Async Event Loop (await): Waiter sends User 1's request to Gemini (await), and while Gemini is thinking, immediately goes to serve Users 2, 3, and 4! As soon as Gemini replies, the loop switches back to finish User 1.
2. What is ASGI?
ASGI (Asynchronous Server Gateway Interface) is simply the modern Python plug/standard that connects Uvicorn (the server) to FastAPI (your code) so async / await and WebSockets/Streaming work.
(Older Python frameworks like traditional Flask/Django used WSGI, which was synchronous and couldn't do await.)
1-Line Interview Summary

"ASGI is Python's async web server standard (used by Uvicorn + FastAPI), and the event loop is the manager that switches to other users' requests whenever code pauses at await (waiting on Gemini or PostgreSQL), giving high concurrency."

### Q2. Why did you use `async with SessionLocal() as db:` in AI tools instead of `Depends(get_db)`?
* **Answer:** `Depends(get_db)` is FastAPI's HTTP route dependency injection — it only runs when FastAPI handles an incoming HTTP request. AI tool functions (`save_quick_note`, `search_database_notes`) are invoked by the **Gemini SDK**, not FastAPI. If `db` were a parameter, Gemini would try to fill it as a text argument and crash. So AI tools open and close their own short-lived DB session manually via `async with SessionLocal() as db:`.

### Q3. How does `StreamingResponse` work in FastAPI?
* **Answer:** Instead of waiting for the entire LLM response before returning JSON, `StreamingResponse` takes an async generator (`yield chunk.text`) and pushes tokens to the client chunk-by-chunk as they arrive from `generate_content_stream` / `send_message_stream`.
* **Error Handling:** Because `200 OK` headers are sent as soon as streaming starts, errors inside the generator must be caught with `try / except` *inside* the generator (yielding a fallback error message) instead of raising an `HTTPException` mid-stream.

---

## 2. Production Resilience & LLM Control

### Q4. How do you handle temporary LLM API failures like `503 UNAVAILABLE` or `429`?
* **Answer:** I use **`tenacity`** with `@retry`:
  * `stop=stop_after_attempt(3)` (1 initial try + 2 retries = 3 total hits).
  * `wait=wait_exponential(multiplier=1, min=2, max=8)` (waits 2s $\to$ 4s so we don't spam an overloaded server).
  * `retry=retry_if_exception_type(genai_errors.ServerError)` (only retries `5xx` server spikes, not `4xx` client bugs).
  * `reraise=True` so the route's `except genai_errors.ServerError:` block catches it and returns a clean `HTTPException(status_code=503, ...)`.

### Q5. How do you force an LLM to return reliable JSON instead of free text?
* **Answer:** Using **Structured Output** — passing a Pydantic `BaseModel` schema (`response_schema=schemas.NoteAnalysis`) with `response_mime_type="application/json"` in `GenerateContentConfig`. Combined with **Few-Shot Prompting** (2–3 input/output examples), accuracy becomes very consistent.

---

## 3. RAG, Vector Search & PDF Chunking

### Q6. Explain the 3 steps of RAG in your project (`ask_notes` / `ask_pdf`).
* **Answer:**
  1. **Retrieve:** Convert the user's question into a 3,072-dimension vector (`gemini-embedding-001`) and query PostgreSQL `pgvector` using `cosine_distance` (`<=>`) to fetch the top matching chunks.
  2. **Augment:** Inject those retrieved chunks into a prompt with strict instructions (*"Answer ONLY using the provided excerpts"*).
  3. **Generate:** Send the augmented prompt to the LLM (`gemini-3.8-flash`) to generate a grounded answer.

### Q7. What is wrong with page-by-page PDF chunking, and how do you fix it?
* **Answer:**
  1. Long pages mix multiple topics into one noisy embedding vector, reducing search accuracy.
  2. Page breaks split sentences in half, losing context.
* **Fix:** Split text into smaller **fixed-size overlapping chunks** (e.g., `800` characters with `150`-character overlap). For huge PDFs (5,000+ pages), use a **carry-over buffer** (process 1 page at a time while keeping only the last `150` chars in RAM) and offload embedding to a **background worker/queue** (`BackgroundTasks` or Celery/Redis).

### Q8. When does pure `pgvector` cosine search fail, and what is Hybrid Search?
* **Answer:** Vector search captures *meaning* (synonyms), **not exact codes/IDs** (like `"INV-9042"` or `"Error 503"`). **Hybrid Search** solves this by running **Vector Search** + **Keyword/Full-Text Search** (PostgreSQL `tsvector` / BM25) in parallel and merging the results (e.g., via Reciprocal Rank Fusion).

### Q9. What is Reranking?
* **Answer:** Two-stage retrieval: first, `pgvector` quickly retrieves the top **20** candidate chunks; second, a **Reranker** (Cross-Encoder / Cohere Rerank) scores each chunk directly against the question and narrows them down to the best **3** chunks before calling the LLM.

### Q10. How do you prevent hallucinations and evaluate a RAG system?
* **Answer:**
  * **Guardrails:** Grounded system prompts (*"Say you don't know if not in context"*), Pydantic schema validation, and input filtering against prompt injection.
  * **Evaluation (e.g., RAGAS):** Measure **Context Precision/Recall** (did DB retrieve the right chunk?), **Faithfulness** (did the LLM stick to the chunk without inventing facts?), and **Answer Relevance**.

---

## 4. Chat Memory & Agentic AI

### Q11. How did you implement persistent multi-turn Chat Memory in FastAPI?
* **Answer:** Because HTTP requests are stateless, `chats.create()` only keeps memory in RAM for one request. I store messages (`session_id`, `role`, `content`) in PostgreSQL (`chat_messages` table), load past messages for that `session_id`, convert them to `types.Content(role=..., parts=[...])`, pass them into `chats.create(..., history=history)`, and save both the new user prompt and model reply back to PostgreSQL. *(In production, limit to the last ~20 messages or summarize older turns to save tokens.)*

### Q12. Have you built Agentic AI? What is LangChain vs. LangGraph?
* **Answer:**
  * **Agentic AI (Level 1 — Built):** I built a multi-tool autonomous agent (`/notes/ai/autonomus-agent`) where the LLM decides which Python tools to call (`get_current_weather`, `save_quick_note`, `search_database_notes`) and reads/writes PostgreSQL autonomously.
  * **LangChain:** A library of pre-built connectors/loaders/chunkers useful when swapping between multiple LLM providers.
  * **LangGraph:** A framework for **Level 2 stateful multi-step / multi-agent workflows** (loops with self-correction, conditional branching, human-in-the-loop approval).
