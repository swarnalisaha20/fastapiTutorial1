# GenAI Developer Roadmap (FastAPI + LLMs)

*Note to AI Assistant: Remember to keep explanations step-by-step and use simple English/Laravel analogies!*

## Phase 1: Advanced LLM Control
- [x] Learn "System Prompts" (Giving the AI a specific personality, like a strict teacher or code reviewer).
- [x] Learn Structured Output (Forcing the AI to return perfect JSON data instead of plain text).
- [x] Learn "Few-Shot Prompting" (Giving the AI examples to make it much smarter).

## Phase 2: RAG (Retrieval-Augmented Generation)
- [x] Understand Vector Databases (Installing the `pgvector` extension in PostgreSQL).
- [x] Learn "Embeddings" (Turning text into numbers so the database can search it).
- [x] Build a "Chat with my Database" feature (The AI reads your private notes before answering the user).

## Phase 3: AI Agents & Tools (Function Calling)
- [x] Learn Function Calling (Giving the AI permission to trigger Python functions).
- [x] Build a tool (e.g., an AI that can check the real-time weather or search the internet).
- [x] Combine everything: Build a fully autonomous AI Assistant (`POST /notes/ai/autonomus-agent` with `aio` multi-tool calling).

## Phase 4: Document RAG (Chat with PDF)
- [x] Install `pypdf` and create `DocumentChunk` model (`models.py`) with `Vector(3072)`.
- [x] Build `POST /notes/upload-pdf` (in-memory PDF parsing + async embedding storage).
- [x] Build `POST /notes/ask-pdf` (cosine similarity search + grounded answer).
- [x] Fix `contents=prompt` typo in `/ask-pdf` and test PDF Document RAG in Swagger UI.

## Phase 5: Production GenAI (Job-Ready Interview Skills) — CURRENT STEP
- [ ] **Task 1:** Resilience & Retry logic with exponential backoff (`tenacity` + `HTTPException` for `503 UNAVAILABLE` / `429` errors).
- [ ] **Task 2:** Streaming responses using FastAPI `StreamingResponse` (Server-Sent Events / SSE).
- [ ] **Task 3:** Smarter text chunking (overlapping character/paragraph splits instead of full-page chunks).
- [ ] **Task 4:** Chat memory + Agent orchestration concepts (LangChain / LangGraph / Hybrid Search / Reranking / Evaluation).
