# 📋 Pending Task: Document RAG — "Chat with Uploaded PDF"

***⚠️ DIRECTIVE FOR ANY AI ASSISTANT ON THE OFFICE COMPUTER ⚠️***
**The user is a Laravel developer transitioning into a Full-Stack Python GenAI Developer.**
**DO NOT modify the code or DB automatically. The user types/edits the code themselves.**
**Guide them step-by-step in simple English with Laravel analogies.**

---

## 🎯 Goal: Build & Test "Chat with My Uploaded PDF" API

We are creating and testing two endpoints:
1. `POST /notes/upload-pdf` ➔ User uploads a PDF file. The API reads the text, splits it into page chunks, generates 3,072 vector embeddings, and stores them in PostgreSQL!
2. `POST /notes/ask-pdf` ➔ User asks any question about the uploaded document, and the AI answers based strictly on the PDF!

### 📊 Current Progress:
- [x] **Step 1:** `pypdf` installed (and saved in `requirements.txt`).
- [x] **Step 2:** `DocumentChunk` model added to `models.py`.
- [x] **Step 3:** `POST /notes/upload-pdf` written in `routers/notes.py`.
- [x] **Step 4:** `POST /notes/ask-pdf` written in `routers/notes.py` *(⚠️ **1 quick fix needed before testing:** on line 117 of `routers/notes.py`, change `content=prompt` ➔ `contents=prompt`)*.
- [ ] **Step 5:** Fix line 117 typo, start Uvicorn, and run the **PDF Test Cases** below in Swagger UI!

---

## 📝 Step-by-Step Implementation Guide

Follow these steps in order when you sit at your office computer:

---

### Step 1: Install `pypdf`
Open PowerShell (with your `venv` active) and install the PDF reader:
```powershell
pip install pypdf
```

---

### Step 2: Create a New Model for Document Chunks in `models.py`
Open `models.py`. At the bottom, add a new table model to store pages/chunks of uploaded documents:

```python
class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), index=True)
    chunk_text = Column(Text)
    embedding = Column(Vector(3072), nullable=True)
```

In pgAdmin, create the table directly or let FastAPI lifespan create it:
```sql
CREATE TABLE IF NOT EXISTS document_chunks (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255),
    chunk_text TEXT,
    embedding vector(3072)
);
```

---

### Step 3: Add the PDF Upload Route in `routers/notes.py`
Open `routers/notes.py`. Add these imports at the top:
```python
from fastapi import UploadFile, File
from pypdf import PdfReader
import io
```

*(Laravel analogy: `UploadFile` is just like Laravel's `$request->file('document')`!)*

Now add the upload endpoint to `routers/notes.py`:

```python
@router.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    """Uploads a PDF, extracts text, chunks it, and saves embeddings into PostgreSQL."""
    
    # 1. Read the uploaded PDF file in memory
    contents = await file.read()
    pdf_reader = PdfReader(io.BytesIO(contents))
    
    saved_chunks_count = 0

    # 2. Loop through each page of the PDF
    for page_num, page in enumerate(pdf_reader.pages):
        text = page.extract_text()
        if not text or not text.strip():
            continue
            
        # 3. Generate vector embedding for this page/chunk
        embed_resp = await ai_client.aio.models.embed_content(
            model='gemini-embedding-001',
            contents=text
        )
        vector = embed_resp.embeddings[0].values
        
        # 4. Save into document_chunks table
        chunk_entry = models.DocumentChunk(
            filename=file.filename,
            chunk_text=text,
            embedding=vector
        )
        db.add(chunk_entry)
        saved_chunks_count += 1
        
    await db.commit()
    
    return {
        "message": f"Successfully processed {file.filename}!",
        "pages_indexed": saved_chunks_count
    }
```

---

### Step 4: Add the "Ask PDF" Endpoint in `routers/notes.py`
Add the question-answering endpoint right below the upload route:

```python
@router.post("/ask-pdf")
async def ask_pdf(query_data: schemas.SearchQuery, db: AsyncSession = Depends(get_db)):
    """Asks questions specifically to your uploaded PDF documents using vector search."""
    
    # 1. Turn user question into 3,072 numbers
    question_embed = await ai_client.aio.models.embed_content(
        model='gemini-embedding-001',
        contents=query_data.question
    )
    q_vector = question_embed.embeddings[0].values
    
    # 2. Vector search in document_chunks table for top 2 relevant pages
    query = (
        select(models.DocumentChunk)
        .where(models.DocumentChunk.embedding.isnot(None))
        .order_by(models.DocumentChunk.embedding.cosine_distance(q_vector))
        .limit(2)
    )
    result = await db.execute(query)
    matching_chunks = result.scalars().all()
    
    if not matching_chunks:
        return {"answer": "No relevant information found in uploaded documents."}
        
    context = "\n\n---\n\n".join([f"Source ({c.filename}):\n{c.chunk_text}" for c in matching_chunks])
    
    # 3. Ask Gemini to answer based strictly on the PDF content
    prompt = f"""
You are an expert document assistant. Answer the user's question using ONLY the following excerpts from their uploaded PDF:

--- DOCUMENT EXCERPTS ---
{context}
-------------------------

Question: {query_data.question}
"""
    response = await ai_client.aio.models.generate_content(
        model='gemini-3.8-flash',
        contents=prompt
    )
    
    return {
        "question": query_data.question,
        "sources": [c.filename for c in matching_chunks],
        "ai_answer": response.text.strip()
    }
```

---

### Step 5: Test in Swagger UI (`/docs`) with Sample PDF & Test Cases

1. Fix the 1-line typo in `routers/notes.py` (line 117): change `content=prompt` ➔ `contents=prompt`.
2. Start the server (`uvicorn main:app --reload`) and open `http://127.0.0.1:8000/docs`.

#### A. Make a 3-Page Test PDF (`company_handbook.pdf`)
Copy each page below into Word / Google Docs with a page break (`Ctrl + Enter`) between pages, and export as PDF. *(Using 3 distinct pages proves `limit(2)` cosine vector search picks the right pages!)*

**Page 1:**
```text
NovaTech Solutions - Employee Leave & Work Policy (2026)

1. Working Hours & Remote Work
Standard office hours are 10:00 AM to 6:30 PM, Monday to Friday. Employees are eligible for hybrid work after completing their 90-day probation period. Hybrid employees work from the Kolkata office on Tuesdays and Thursdays, and remotely on the remaining days.

2. Annual & Sick Leave
Every full-time employee receives 18 paid annual leaves and 10 paid sick leaves per calendar year. Unused annual leaves up to 5 days can be carried forward to the next year. Leave requests longer than 3 consecutive days require manager approval at least 7 days in advance.
```

**Page 2:**
```text
NovaTech Solutions - IT & Laptop Reimbursement Policy

1. Laptop & Hardware Allowance
New backend and GenAI engineers receive a MacBook Pro (M4, 32GB RAM) or an equivalent Linux workstation. Employees also get a one-time home office setup reimbursement of ₹25,000 for an ergonomic chair, monitor, or desk.

2. Cloud & AI API Keys
Developers must never commit .env files, database passwords, or Gemini API keys to GitHub. Staging database credentials rotate automatically on the 1st of every month via AWS Secrets Manager.
```

**Page 3:**
```text
NovaTech Solutions - Travel & Food Benefits

1. Business Travel & Meals
Employees traveling for client meetings are reimbursed up to ₹1,500 per day for meals and up to ₹6,000 per night for hotel stays. Cab rides from the airport or railway station are 100% covered upon submitting receipts in the HR portal.

2. Team Outings
Every quarter, each engineering squad receives ₹2,000 per team member for a team dinner or outing.
```

#### B. Run These 6 Test Cases in Swagger UI:
1. **`POST /notes/upload-pdf`:** Upload `company_handbook.pdf` ➔ Expect `{"message": "Successfully processed company_handbook.pdf", "pages_indexed": 3}`.
2. **`POST /notes/ask-pdf` (Exact Match):**
   `{"question": "How many paid sick leaves do employees get per year?"}` ➔ Expect **10 paid sick leaves**.
3. **`POST /notes/ask-pdf` (Semantic Search — different wording):**
   `{"question": "How much money can I claim for buying a desk and monitor for my home setup?"}` ➔ Expect **₹25,000** (from Page 2).
4. **`POST /notes/ask-pdf` (Page 3 Detail):**
   `{"question": "What is the hotel budget per night during client travel?"}` ➔ Expect **up to ₹6,000 per night**.
5. **`POST /notes/ask-pdf` (Multi-Fact Security Check):**
   `{"question": "Am I allowed to push my Gemini API key to GitHub, and when do staging DB passwords change?"}` ➔ Expect **Never commit `.env` or API keys; staging DB rotates on the 1st of every month**.
6. **`POST /notes/ask-pdf` (Negative / Hallucination Test):**
   `{"question": "Does NovaTech provide free gym membership or dental insurance?"}` ➔ Expect AI to say **this information is not in the provided document excerpts** (no guessing!).