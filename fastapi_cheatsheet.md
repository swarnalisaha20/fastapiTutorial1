# FastAPI Cheat Sheet (Day 1)

### 1. Project Setup
```powershell
python -m venv venv           # Create virtual environment
.\venv\Scripts\activate       # Activate it (Windows)
pip install "fastapi[all]"    # Install FastAPI
pip install "sqlalchemy[asyncio]" asyncpg  # Install Database tools
```

### 2. Run the Server
```powershell
uvicorn main:app --reload
```
*Note: `--reload` restarts the server automatically when you save. Go to `http://127.0.0.1:8000/docs` to see the auto-generated testing UI (Swagger).*

### 3. Basic Routing (Like Laravel Routes)
```python
from fastapi import FastAPI

app = FastAPI()

# @app.get("/") is a decorator. It tells FastAPI this function handles GET requests to the home page (like Route::get in Laravel)
@app.get("/")
def home():
    return {"message": "Hello World"}
```

### 4. Data Validation with Pydantic (Like Laravel Form Requests)
```python
from pydantic import BaseModel

# BaseModel automatically validates data (e.g. makes sure price is a number). 
# If a user sends bad data, FastAPI automatically returns a 422 Error.
class Item(BaseModel):
    name: str
    price: float

@app.post("/items/")
def create_item(item: Item):
    return {"message": f"Item {item.name} costs {item.price}"}
```

### 5. Database Setup (SQLAlchemy) in `database.py`
In Laravel you use `Eloquent` and `.env`. In FastAPI, we write a file to connect:
```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base

# 1. Connection String: Like your .env file
DATABASE_URL = "postgresql+asyncpg://postgres:root@localhost/fastapi_ai"

# 2. Engine: The actual machine that physically talks to Postgres. It manages the connection.
engine = create_async_engine(DATABASE_URL)

# 3. SessionLocal: A temporary workspace (like a shopping cart). 
# You put data here, and when you are ready, you "commit" it to save it.
SessionLocal = async_sessionmaker(bind=engine)

# 4. Base: The master class. Every model we make will inherit this (like 'extends Model' in Laravel)
Base = declarative_base()
```

### 6. Database Models in `models.py`
Combines Laravel's Model and Migration into one file:
```python
from sqlalchemy import Column, Integer, String, Text
from database import Base

class Note(Base):
    __tablename__ = "notes"
    
    # index=True is like an index in a book. It tells Postgres to make searching by this column instantly fast!
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), index=True)
    content = Column(Text)
```

### 7. Auto-Create Tables on Startup (in `main.py`)
This replaces `php artisan migrate`. It automatically creates tables when the server starts.
```python
from contextlib import asynccontextmanager
from database import engine
import models

# @asynccontextmanager tells FastAPI this function manages the "startup" and "shutdown" life of the app
@asynccontextmanager
async def lifespan(app: FastAPI):
    # engine.begin() safely opens the door to the database
    async with engine.begin() as conn:
        # models.Base.metadata holds a list of all your models. 
        # create_all tells Postgres to physically build the tables if they don't exist.
        await conn.run_sync(models.Base.metadata.create_all)
    
    # yield means "pause here and let the server run for users"
    yield

app = FastAPI(lifespan=lifespan)
```

### 8. Managing Database Connections Safely (`get_db`)
Because FastAPI runs constantly, we must safely open and close the database connection for every single user request so the server doesn't crash from memory overload.
```python
async def get_db():
    # 1. Open a new temporary session (shopping cart) for the user
    db = SessionLocal()  
    try:
        # 2. Hand the session over to the route to do its job
        yield db         
    finally:
        # 3. No matter what happens (even errors), ALWAYS safely close the connection!
        await db.close() 
```

### 9. Using the Database in a Route (`Depends`)
To actually use our database inside a route, we use **Dependency Injection**. 
```python
from fastapi import Depends

# Depends(get_db) tells FastAPI: "Before running this route, run get_db() first, give me the 'db' session, and close it when I'm done!"
@app.get("/notes")
def get_all_notes(db = Depends(get_db)):
    return {"message": "This route now has safe access to the database!"}
```

### 10. Async, Await, and Saving Data (Quick Answers)

* **Why use `async def`?**
  If you want to use the word `await` inside a function, Python forces you to start the function with `async def`.

* **What does `await` do?**
  It means "pause right here". When you say `await db.commit()`, the code pauses until the database finishes saving. While it waits, the server goes to help other users (it never freezes!).

* **Why `db.add()` and then `db.commit()`?**
  SQLAlchemy works like a shopping cart:
  1. `db.add()`: Puts data in your cart (not saved to database yet).
  2. `db.commit()`: Clicks "Checkout" (physically saves to the database).
  This is great because you can add 10 items to your cart, and save them all at the exact same time with just one `commit()`!

### 11. Reading Data (GET)
To read data in SQLAlchemy, we have to build a query, execute it, and strip the wrapper.
```python
from sqlalchemy import select

# GET ALL NOTES
@app.get("/notes/")
async def get_notes(db: AsyncSession = Depends(get_db)):
    query = select(models.Note)
    result = await db.execute(query)
    # .scalars().all() strips away the weird grid wrapper and gives a clean list
    notes = result.scalars().all() 
    return {"notes": notes}

# GET ONE NOTE BY ID
@app.get("/notes/{note_id}")
async def get_single_note(note_id: int, db: AsyncSession = Depends(get_db)):
    query = select(models.Note).where(models.Note.id == note_id)
    result = await db.execute(query)
    # .scalar_one_or_none() grabs exactly one note, or returns None if missing
    note = result.scalar_one_or_none()
    return {"note": note}
```

### 12. Updating Data (PUT)
Find it, change it, and commit it!
```python
@app.put("/notes/{note_id}")
async def update_note(note_id: int, update_data: NoteCreate, db: AsyncSession = Depends(get_db)):
    # ... find the note first ...
    note.title = update_data.title
    note.content = update_data.content
    await db.commit()
    await db.refresh(note)
    return {"note": note}
```

### 13. Deleting Data (DELETE)
Find it, delete it, and commit it!
```python
@app.delete("/notes/{note_id}")
async def delete_note(note_id: int, db: AsyncSession = Depends(get_db)):
    # ... find the note first ...
    await db.delete(note)
    await db.commit()
    return {"message": "Deleted!"}
```

### 14. Quick Debugging & Questions (Day 2)

* **Why did my Swagger UI JSON box disappear?**
  If you write `note = NoteCreate`, Python thinks you are setting a default value, which ruins the Swagger interface. Always use a colon for Type Hints: `note: NoteCreate`.

* **What does `await db.refresh(new_note)` do?**
  When you save a new note to PostgreSQL, the database automatically creates an `id` for it. `db.refresh()` tells Python to quickly look at the database and grab that new `id` so your code can use it immediately in the API response.

### 15. AI Integration (Google Gemini)
To connect your FastAPI app to the AI, first install the package: 
`pip install google-genai`

Then, use this code to create a chat endpoint:
```python
from google import genai
from pydantic import BaseModel

# 1. Connect to Gemini (Store this key safely!)
ai_client = genai.Client(api_key="YOUR_API_KEY_HERE")

class PromptRequest(BaseModel):
    message: str

# 2. Ask the AI a question
@app.post("/ai/chat")
async def chat_with_ai(request: PromptRequest):
    # 'gemini-2.5-flash' is the model name for fast, general tasks
    response = ai_client.models.generate_content(
        model='gemini-3.8-flash',
        contents=request.message,
    )
    return {"ai_answer": response.text}
```

### 16. Building a GenAI Feature (AI + Database)
Here is how to combine AI and PostgreSQL into one powerful route. In this example, the user only sends text content, the AI automatically generates a title for it, and then we save it all to the database!

```python
class SmartNoteCreate(BaseModel):
    content: str

@app.post("/smart-notes/")
async def create_smart_note(request: SmartNoteCreate, db: AsyncSession = Depends(get_db)):
    
    # 1. Ask AI to generate a title
    prompt = f"Generate a short title for this note: {request.content}"
    ai_response = ai_client.models.generate_content(
        model='gemini-3.8-flash',
        contents=prompt,
    )
    generated_title = ai_response.text.strip()
    
    # 2. Save the AI's title and User's content to PostgreSQL
    new_note = models.Note(title=generated_title, content=request.content)
    db.add(new_note)
    await db.commit()
    await db.refresh(new_note)
    
    return {"note": new_note}
```

### 17. Project Architecture (Routers & Schemas)
In production, we separate files just like Laravel separates Models, Controllers, and Requests:
* **`models.py`**: Database tables (like Laravel Eloquent Models).
* **`schemas.py`**: Pydantic models (like Laravel Form Requests) for validating incoming and outgoing JSON.
* **`routers/notes.py`**: Grouped endpoints using `APIRouter()` (like Laravel Controllers).
* **`main.py`**: Boots the app and includes routers with `app.include_router(notes.router)`.

### 18. System Prompts (Giving the AI a Role)
Tell the AI who it is and how to behave before it answers questions:
```python
from google.genai import types

ai_config = types.GenerateContentConfig(
    system_instruction="You are a grumpy old pirate. Answer using pirate slang."
)

response = ai_client.models.generate_content(
    model='gemini-3.8-flash',
    contents=request.message,
    config=ai_config
)
```

### 19. Structured Output (Forcing the AI to Return JSON)
Force the AI to output valid JSON matching a Pydantic schema:
```python
# 1. Define desired JSON structure
class NoteAnalysis(BaseModel):
    summary: str
    sentiment: str
    category: str

# 2. Force it in config
ai_config = types.GenerateContentConfig(
    response_mime_type="application/json",
    response_schema=NoteAnalysis
)

response = ai_client.models.generate_content(
    model='gemini-3.8-flash',
    contents=prompt,
    config=ai_config
)
# response.text is guaranteed to be a valid JSON string!
```

### 20. Few-Shot Prompting (Giving Examples)
Teach the AI by providing 2–3 examples of `Input -> Output` in the prompt before the real question:
```python
prompt = """
Classify customer tickets:

Example 1:
Input: "Where is my invoice?"
Output: Urgency=LOW, Department=BILLING

Example 2:
Input: "Database server crashed!"
Output: Urgency=CRITICAL, Department=DATABASE

Now classify:
Input: "Payment failed and card was charged!"
"""
```

### 21. Common AI Terminology & Errors
* **`response_mime_type="application/json"`**: MIME type is the official web label for file formats. Telling the AI this MIME type forces it to speak in JSON instead of plain English.
* **`503 UNAVAILABLE`**: Not a bug in your code. Means Google's free servers have a temporary traffic spike. Wait 5 seconds and retry.
* **Forgot `return` in route**: If an endpoint returns `null`, check if you forgot the `return {"key": data}` line at the end of your function!

### 22. Embeddings (The Heart of Vector Search)
* **What is an Embedding?**
  Computers cannot understand the meaning of words, only numbers. An Embedding turns a sentence into a list of numbers (a "Vector").
  Example: `"Puppy"` and `"Dog"` will have almost identical numbers, while `"Airplane"` will have completely different numbers.
* **Why use Embeddings over SQL `LIKE '%word%'`?**
  SQL `LIKE` only matches exact spelling. Embeddings match **meaning**! A search for `"vehicle issue"` will find notes about `"broken car"`, even with zero matching words.
* **Generating Embeddings in Python:**
  We use Google's `gemini-embedding-001` model:
  ```python
  response = ai_client.models.embed_content(
      model='gemini-embedding-001',
      contents="Your text here"
  )
  vector = response.embeddings[0].values  # Returns 3,072 numbers!
  ```

### 23. PostgreSQL + `pgvector` (Vector Database)
* **Why do we need `pgvector`?**
  Default PostgreSQL only understands normal types (`INT`, `VARCHAR`). It doesn't know what a 3,072-number array is or how to compare them.
* **What is `CREATE EXTENSION IF NOT EXISTS vector;`?**
  Just like installing a PHP/Laravel extension or Composer package, this SQL command turns on the pgvector plugin inside your PostgreSQL database so it can store `vector(3072)` columns and run ultra-fast vector math.
* **What to do if `extension 'vector' is not available` on Windows?**
  Windows doesn't include the compiled C files by default. You copy the pre-compiled `vector.dll` into `PostgreSQL/17/lib` and the `vector.control` / `.sql` files into `PostgreSQL/17/share/extension`.
* **Adding the Vector Column in SQLAlchemy (`models.py`):**
  ```python
  from pgvector.sqlalchemy import Vector

  class Note(Base):
      __tablename__ = "notes"
      id = Column(Integer, primary_key=True)
      title = Column(String(100))
      content = Column(Text)
      embedding = Column(Vector(3072), nullable=True)  # Stores 3072 numbers!
  ```
* **Adding the Column in pgAdmin:**
  ```sql
  ALTER TABLE notes ADD COLUMN IF NOT EXISTS embedding vector(3072);
  ```

### 24. Debugging & Common Errors (Embeddings)
* **`404 NOT_FOUND: models/text-embedding-004 not found`:**
  Google deprecated older embedding model names in the new SDK. Use `gemini-embedding-001` instead.
* **`vector[5]` vs `vector[:5]` in Python:**
  `vector[5]` gets only ONE number (the 6th item). `vector[:5]` gets a **slice** (the first 5 numbers).
* **Order of lines matters in Python:**
  Always initialize `ai_client = genai.Client(...)` **above** any route functions that use `ai_client`.

### 25. RAG (Retrieval-Augmented Generation)
* **What is RAG?**
  Giving an LLM access to private, live company/user data without retraining the model.
* **The 3 Steps of RAG:**
  1. **R (Retrieve):** Convert user query to an embedding vector, then query PostgreSQL (`pgvector`) to find the most semantically relevant records using Cosine Distance.
  2. **A (Augment):** Inject the retrieved records into the prompt as private context.
  3. **G (Generate):** Ask the LLM to answer the user query based **strictly** on the injected context.
* **Vector Distance in SQLAlchemy (`pgvector`):**
  Use `.cosine_distance(question_vector)`:
  ```python
  query = (
      select(models.Note)
      .where(models.Note.embedding.isnot(None))
      .order_by(models.Note.embedding.cosine_distance(question_vector))
      .limit(2)
  )
  result = await db.execute(query)
  matching_notes = result.scalars().all()
  ```
* **Why RAG is better than fine-tuning:**
  * Zero expensive training costs.
  * Instant updates: as soon as a user adds/updates a note in DB, the AI immediately knows about it.
  * Reduced hallucinations: the AI is instructed to rely solely on verified private notes.

---

### 26. AI Concepts: AI vs GenAI vs LLM vs SDK (The Big Picture)

* **AI (Artificial Intelligence):** The broad field of machines doing human-like tasks (recognizing objects, chess).
  * *Traditional / Predictive AI:* Sorts or classifies data without creating new content. Example: An email spam filter that outputs a simple label: **Spam: Yes/No**.
* **GenAI (Generative AI):** The subfield of AI that **creates brand new content** (text, images, code) out of thin air. Example: Writing a complete, personalized 3-paragraph reply to a customer.
* **LLM (Large Language Model):** The giant neural network brain trained on billions of pages of text (e.g. `gemini-3.8-flash`, `GPT-4`). It understands language, reasons about concepts, and generates text. Lives on Google's cloud servers.
* **SDK (Software Development Kit):** The normal helper library installed on your computer (`google-genai`). It is **NOT** an AI. It is just the messenger (like a Laravel Composer package) that makes HTTP calls to Google and invokes Python functions.

> **Analogy:**
> * **Chef in kitchen** = LLM (Gemini) — has the brain and recipes.
> * **Waiter** = SDK (`google-genai`) — carries orders and food back and forth.
> * **Customer** = You / FastAPI — placing the order and receiving the final dish.

---

### 27. AI Agents & Function Calling (Giving Tools to the AI)

* **What is an AI Tool?**
  A standard Python function (e.g., `get_current_weather(city: str) -> str`) registered with Gemini so the AI can retrieve live external data or take real-world actions.
* **What is `-> str` in Python?**
  * It is a **Return Type Hint** (in PHP: `function getWeather(string $city): string`).
  * Tells both Python and Gemini: *"This function will return a string."*
  * Gemini reads this signature to understand what kind of data the tool produces!
* **Why `if "mumbai" in city_lower:` instead of `==`?**
  * `==` requires an exact match (like `$city == "mumbai"`). Fails if user or AI passes `"mumbai city"`.
  * `in` checks if the substring exists inside the text (like PHP `str_contains($city, 'mumbai')`). Handles variations gracefully!

---

### 28. Anatomy of an Agent Function: Line-by-Line Breakdown & Inner Flow

Here is the exact code from `routers/notes.py`:

```python
async def agent_chat(request: schemas.PromptRequest):

    # 1. Create a chat session with tool registered
    chat = ai_client.chats.create(
        model = 'gemini-3.8-flash',
        config = types.GenerateContentConfig(
            tools = [get_current_weather]
        )
    )

    # 2. Send the message using send_message
    response = chat.send_message(request.message)

    return {"ai_answer": response.text}
```

#### Part 1: Who Owns Which Line of Code?

* `async def agent_chat(request: schemas.PromptRequest):`
  * **Your Code (FastAPI):** A standard FastAPI route function receiving incoming HTTP request JSON.

* `chat = ai_client.chats.create(`
  * **SDK:** `ai_client` and `.chats.create()` are methods provided by the `google-genai` Python library installed on your computer.

* `model = 'gemini-3.8-flash',`
  * **LLM:** You are specifying the exact **LLM brain** that lives on Google's cloud servers.

* `config = types.GenerateContentConfig(tools = [get_current_weather])`
  * **SDK + Your Code:** `types.GenerateContentConfig` is a data class from the **SDK**. `[get_current_weather]` is a normal Python function written by **You**.
  * The **SDK** inspects your Python function and converts its name, parameters (`city: str`), and docstring into a JSON schema to send to the LLM.

* `response = chat.send_message(request.message)`
  * **GenAI in Action:** This single line triggers the entire **GenAI** conversation cycle between the **SDK** and the **LLM**.

* `return {"ai_answer": response.text}`
  * **Your Code (FastAPI):** Grabbing the final text response produced by the AI and sending JSON back to the user.

---

#### Part 2: The Inner Flow — Step-by-Step (Who does what behind the scenes?)

When a user asks: *"Hey, what's the weather in Kolkata? Should I carry an umbrella?"*

```
[User Browser]
      │
      ▼
1. YOUR CODE (FastAPI):
   Receives the HTTP request. Extracts `request.message`.
      │
      ▼
2. SDK (google-genai):
   Reads your local `get_current_weather` function signature.
   Packages:
     - User message: "Weather in Kolkata?..."
     - Tool description: "function get_current_weather(city: string)"
   Sends this package over the internet (HTTP POST) to Google.
      │
      ▼
3. LLM (Gemini 3.8 Flash):
   The LLM brain reads the English text.
   It reasons: "I don't have real-time weather in my memory, but I was given a tool 'get_current_weather'.
               I see the user mentioned 'Kolkata'.
               Therefore, I request a call to: get_current_weather(city='Kolkata')."
   The LLM does NOT execute Python code! It just replies with a special request:
   "Please execute get_current_weather('Kolkata') and give me the result."
      │
      ▼
4. SDK (google-genai):
   Receives the instruction from the LLM.
   The SDK says: "Gemini wants me to run `get_current_weather('Kolkata')`."
   The SDK actually invokes YOUR Python function on your local computer.
      │
      ▼
5. YOUR CODE (get_current_weather):
   Runs locally: `get_current_weather("Kolkata")`
   Returns: `"29°C, Partly Cloudy"`.
      │
      ▼
6. SDK (google-genai):
   Takes that string `"29°C, Partly Cloudy"` and sends it back to Gemini over the internet.
      │
      ▼
7. GenAI / LLM (Gemini 3.8 Flash):
   Now the LLM has all the facts!
   It GENERATES (GenAI) a new, polite English sentence:
   "It is currently 29°C and partly cloudy in Kolkata. You probably don't need an umbrella right now, but it might be slightly humid!"
   Sends that text back.
      │
      ▼
8. SDK (google-genai):
   Puts the text into `response.text`.
      │
      ▼
9. YOUR CODE (FastAPI):
   Sends `{"ai_answer": response.text}` back to the user's browser.
```

---

#### Summary of Roles:

* **Your Code:** Holds the API route, receives HTTP requests, and executes the actual tool logic (`get_current_weather`).
* **The SDK (`google-genai`):** The messenger and orchestrator. It makes HTTP calls to Google and invokes your local Python function when the LLM asks for it.
* **The LLM (`gemini-3.8-flash`):** The intelligence. It understands what the user wants, decides *which* tool to call with *what* arguments, and generates the final text answer.
* **GenAI (Generative AI):** The overall capability and final result — creating new, helpful sentences tailored to the live data retrieved by the tool!

---

### 29. When to Use `models.generate_content` vs `chats.create`

| Method | Best Used For | Why? | Example from our Code |
| :--- | :--- | :--- | :--- |
| **`models.generate_content`** | **One-time single requests** | Lightweight, faster, doesn't need conversation memory or back-and-forth loops. | `/notes/ai/ask-notes` (RAG), `/notes/ai/analyze` (JSON), Title generation |
| **`ai_client.chats.create`** | **AI Tools (Function Calling) & Multi-turn Chatbots** | Handles the back-and-forth conversation loop between Gemini and your Python functions without hanging. | `/notes/ai/agent-chat` (Weather tool) |

* **Quick Rule of Thumb:**
  * Have tools (`tools=[...]`)? ➔ Use **`chats.create`** + **`chat.send_message`**.
  * No tools (just simple Q&A or RAG)? ➔ Use **`models.generate_content`**.

---

### 30. Synchronous vs Asynchronous (`aio`) in Google GenAI SDK

* **What does `aio` stand for?**
  * `aio` = **Async I/O** (Asynchronous Input / Output).
  * In the Google GenAI SDK:
    * `ai_client.chats.create(...)` ➔ **Synchronous (blocking)**
    * `ai_client.aio.chats.create(...)` ➔ **Asynchronous (non-blocking)**

* **Why should we always use `ai_client.aio` in FastAPI?**
  * FastAPI endpoints are written using `async def`.
  * **Without `aio` (Synchronous):** When the AI takes 3–5 seconds to respond, Python **freezes completely**. No other user or request can be handled by that process until the AI finishes.
  * **With `aio` (Asynchronous):** When we use `await chat.send_message(...)`, Python pauses *only that single user's task* while waiting for Google's cloud servers, and instantly serves other incoming requests and users in the meantime.

* **Summary Rule for Future Projects:**
  * **YES!** From now on, whenever you write `async def` endpoints in FastAPI, **always use `ai_client.aio`** (e.g. `await ai_client.aio.models.generate_content(...)` or `await ai_client.aio.chats.create(...)`). This ensures your application is 100% production-ready and can handle high concurrency!

---

### 31. The Autonomous Multi-Tool Agent (The Capstone Pattern)

* **What makes an Agent "Autonomous"?**
  Instead of hardcoding which function to run, you register multiple tools in a single chat session (`tools=[tool_1, tool_2, tool_3]`). The LLM independently analyzes the user's natural language input and **decides on its own which tool (if any) to call**.

* **The 3 Core Responsibilities of the `chat` Object:**
  1. **Brain Configuration:** Remembers the `system_instruction` and model parameters for the entire session.
  2. **Toolbox Registry:** Holds live references to your local Python functions so it can run them when Gemini requests a tool call.
  3. **Automatic Loop (AFC):** Automatically handles multi-turn round trips (User prompt ➔ Tool request ➔ Execute function ➔ Send result to Gemini ➔ Return final text).

* **Example Code Structure:**
  ```python
  chat = ai_client.aio.chats.create(
      model='gemini-3.8-flash',
      config=types.GenerateContentConfig(
          system_instruction="You are a personal assistant. Use tools when needed.",
          tools=[get_current_weather, save_quick_note, search_database_notes]
      )
  )
  response = await chat.send_message(request.message)
  return {"agent_response": response.text}
  ```

* **Handling `503 UNAVAILABLE` and High Latency:**
  * **503 Errors:** These occur when Google's free-tier servers face a temporary traffic surge. It is not a code error. Wait 10–20 seconds and retry.
  * **Why Agent responses take longer:** An agent performs 2 full internet round-trips (one to decide to call the tool, and one to formulate the final answer with tool data).

---

### 32. File Uploads & In-Memory PDFs (`await file.read()` & `io.BytesIO`)

* **`contents = await file.read()`**:
  * Reads the uploaded file's raw binary bytes from the incoming HTTP stream into memory.
  * *Laravel Analogy:* Like `$request->file('doc')->getContent();`.
  * *Why `await`?* Reading data over the network is async I/O in FastAPI.

* **`pdf_reader = PdfReader(io.BytesIO(contents))`**:
  * `PdfReader` expects a file-like object, but we have raw bytes in memory (not a file saved on disk).
  * `io.BytesIO(contents)` turns those raw bytes into a virtual "in-memory file" so `PdfReader` can parse pages without writing anything to the hard drive!
  * *Laravel Analogy:* Like using PHP's in-memory stream `fopen('php://memory', 'r+')`.

* **Why `await ai_client.aio.models.embed_content(...)`?**:
  * `aio` = **Async I/O**.
  * PDFs have multiple pages. If you call synchronous `ai_client.models.embed_content`, Python completely freezes while waiting for Google's API for every single page.
  * Using `aio` + `await` keeps your FastAPI server non-blocking and responsive to other users while Google generates the 3,072-dimension vectors.

---

### 33. Document RAG Architecture ("Chat with Uploaded PDF")

* **1. Chunking & Indexing (`POST /notes/upload-pdf`):**
  * **Model (`DocumentChunk`):** Stores `filename`, `chunk_text` (page content), and `embedding` (`Vector(3072)`).
  * **Flow:** Read uploaded bytes ➔ parse pages with `PdfReader` ➔ skip empty pages ➔ embed each page with `gemini-embedding-001` ➔ save all chunks in PostgreSQL and `await db.commit()`.
  * *Why chunk by page/paragraph?* LLMs have context limits and vector search works best when matching specific relevant sections instead of stuffing an entire 100-page PDF into one prompt.

* **2. Retrieval & Grounded Answer (`POST /notes/ask-pdf`):**
  * **Retrieve:** Embed user's question ➔ run `.order_by(models.DocumentChunk.embedding.cosine_distance(q_vector)).limit(2)` to grab top 2 matching chunks.
  * **Augment & Generate:** Inject the retrieved `chunk_text` into a strict prompt (*"Answer ONLY using the following excerpts"*) to prevent AI **hallucinations**.

* **Common SDK Gotcha (`contents` vs `content`):**
  * In `google-genai`, both `embed_content` and `generate_content` require **`contents=...` (plural)** — passing `content=...` throws a `TypeError`.

---

### 34. Why `async with SessionLocal() as db:` Instead of `Depends(get_db)` in AI Tools?

* **`Depends(get_db)` (For API Route Endpoints):**
  * **Who calls it?** FastAPI framework when an HTTP request arrives (e.g., `ask_pdf`, `create_note`).
  * **Laravel Analogy:** Controller Method Dependency Injection (`public function store(Request $request, DatabaseManager $db)`).
  * **Why it FAILS in AI tools:** AI tool functions (`save_quick_note`, `search_database_notes`) are called by **Gemini**, NOT by FastAPI. FastAPI's `Depends()` only works on route endpoints, and Gemini would get confused trying to fill `db` with text and crash.

* **`async with SessionLocal() as db:` (For AI Tools & Background Helpers):**
  * **Who calls it?** Your own Python tool function outside FastAPI's HTTP request lifecycle.
  * **Laravel Analogy:** Calling `DB::table(...)` directly inside a **Queue Job**, **Artisan Command**, or standalone **Helper/Service** class.
  * **How it works:** Opens a fresh DB session on demand, runs your query, and automatically closes/cleans up the connection when the `async with` block finishes.

---

### 35. API Resilience & Exponential Backoff (`generate_with_retry` & `@retry`)

* **Why do we need it?**
  * Cloud LLM APIs occasionally return temporary `503 UNAVAILABLE` spikes. Instead of crashing immediately, production apps retry with **exponential backoff** (waiting longer between each attempt) and return a clean HTTP error if all tries fail.
  * *Laravel Analogy:* `Http::retry(3, 2000)->post(...)` wrapped in `try / catch` returning `abort(503, ...)`.

* **How `@retry(...)` (from `tenacity`) works:**
  * `@retry` is a **Python Decorator** (like Laravel Middleware) that wraps `generate_with_retry` in an automatic async retry loop.
  * `stop=stop_after_attempt(3)` ➔ **3 total API hits** (1 initial call + 2 retries; if Attempt 1 succeeds, it only calls once).
  * `wait=wait_exponential(multiplier=1, min=2, max=8)` ➔ Non-blocking wait: **2s** after 1st fail ➔ **4s** after 2nd fail.
  * `retry=retry_if_exception_type(genai_errors.ServerError)` ➔ Only retries Google server spikes (`5xx`), NOT bad requests or code bugs.
  * `reraise=True` ➔ After 3 failed tries, re-raises the original `ServerError` so your route's `except` block can handle it cleanly.

* **Understanding `google.genai.errors` (`genai_errors`):**
  * `genai_errors.ServerError` ➔ **5xx** errors (`500`, `503 UNAVAILABLE`, `504`) — Google's server is busy, safe to retry!
  * `genai_errors.ClientError` ➔ **4xx** errors (`400`, `401/403` bad key, `404` wrong model, `429` quota) — your request issue.
  * `genai_errors.APIError` ➔ Parent class of both `ServerError` and `ClientError`.

* **Clean Route Pattern:**
  ```python
  try:
      response = await generate_with_retry(prompt)
  except genai_errors.ServerError:
      raise HTTPException(status_code=503, detail="AI service is temporarily busy. Please try again.")
  ```

---

### 36. Streaming Responses (`StreamingResponse` & `yield`) — Interview Quick Notes

* **Why stream?** Instead of making the user wait 3–6s for the full paragraph, FastAPI sends each AI token/chunk live as it arrives (ChatGPT effect).
* **`return` vs `yield`:**
  * `return` finishes the function and sends one final answer.
  * `yield` turns a function into a **Generator** — it sends one piece and **pauses** (like a bookmark) until the next piece is requested.
* **Why 2 functions (`chat_stream` + inner `token_generator`)?**
  * A single function **cannot** both `return StreamingResponse(...)` and `yield chunk.text`.
  * `chat_stream` returns `StreamingResponse(...)` immediately to open the HTTP pipe; inner `token_generator` yields words over time (putting it inside lets it read `request.message` directly).
* **How pause & resume work automatically (called ONLY ONCE):**
  * Calling `token_generator()` inside `StreamingResponse(token_generator())` **does NOT restart it multiple times** — it creates **one** paused Generator object.
  * FastAPI's `StreamingResponse` runs a loop (`async for`) asking for the next piece; Python freezes at `yield` and resumes from that exact line for each new chunk.
* **Error handling in streams:**
  * Always put `try / except` **inside** `token_generator()` and `yield` a fallback message on `ServerError` — because `200 OK` headers are already sent once streaming starts (otherwise `curl` drops with error `18`).
* **`models.generate_content_stream` vs `chats.create` (`send_message_stream`):**
  * One-off prompt ➔ `await ai_client.aio.models.generate_content_stream(...)`
  * With tools or chat history ➔ `chat = ai_client.aio.chats.create(...)` then `await chat.send_message_stream(...)`
  * *Media types:* `text/plain` (simple text/terminal `curl.exe -N`) vs `text/event-stream` with `f"data: {chunk.text}\n\n"` (SSE for React/Next.js frontends).

  | Normal | Streaming |
  | :--- | :--- |
  | `await ai_client.aio.models.generate_content(...)` | `await ai_client.aio.models.generate_content_stream(...)` |
  | `await chat.send_message(...)` | `await chat.send_message_stream(...)` |

---

### 37. Repeating / Follow-Up Questions on 1 Topic (`generate_content` vs `send_message`)

* **Use `chats.create` + `send_message` (or `send_message_stream`)** when talking repeatedly on the same topic.
  * **`generate_content`** = **No memory.** Every call is stateless and forgets previous questions.
  * **`chats.create` + `send_message`** = **Keeps conversation memory.** Gemini remembers earlier turns (e.g., Turn 1: *"What is pgvector?"* $\to$ Turn 2: *"Give an example of it"*).
* **Web API / Interview Note:** In FastAPI, a `chat` object created inside a route dies when the HTTP request ends. For real multi-turn web apps, save messages in **PostgreSQL/Redis** and pass them into `chats.create(..., history=saved_messages)` on the next request.

---

### 38. Overlapping Text Chunking & Agentic AI (Interview Quick Notes)

* **Interview Question: *"What is wrong with page-by-page PDF chunking?"***
  1. **Too much noise:** If 1 page has 1,000 words covering 4 different topics, one embedding vector averages everything together, making search less accurate.
  2. **Broken sentences:** If a sentence starts at the bottom of Page 1 and ends at the top of Page 2, cutting strictly by page breaks the meaning in half!
* **The Fix — Fixed-Size Overlapping Chunks:**
  * Split text into smaller pieces (e.g., `chunk_size = 800` chars) with an `overlap` (e.g., `150` chars) so the end of Chunk 1 repeats at the start of Chunk 2:
    ```python
    start += chunk_size - overlap
    ```
  * *Pro tip:* Join all PDF pages first before chunking so context across page breaks stays intact.

* **Interview Question: *"Have you built Agentic AI?"***
  * **Level 1 (Built ✅):** **Single-Agent Tool Calling** (`POST /notes/ai/autonomus-agent`) — LLM autonomously decides which backend tool (`get_current_weather`, `save_quick_note`, `search_database_notes`) to run and interacts with PostgreSQL.
  * **Level 2 (Advanced Concept):** **Multi-Step / Multi-Agent Workflows (e.g., LangGraph)** — agents that loop to self-correct, ask for human approval, or split work across Planner/Researcher/Writer agents.

---

### 39. Persistent Chat Memory in PostgreSQL (`/notes/ai/memory-chat`)

* **Why?** HTTP APIs are stateless — a `chat` object created inside a route dies when the request finishes. Saving messages in PostgreSQL (`chat_messages` table: `session_id`, `role`, `content`) lets the AI remember across separate requests/page refreshes.
  * *Laravel Analogy:* `ChatMessage::where('session_id', $id)->orderBy('id')->get()` before calling the AI.
* **4-Step Flow:**
  1. **Load history:** Query `ChatMessage` by `session_id` (if Turn 1 has no rows, `[]` starts a fresh chat cleanly).
  2. **Convert to Gemini format:** `[types.Content(role=msg.role, parts=[types.Part.from_text(text=msg.content)]) ...]` *(Note: `parts=` is plural!)*.
  3. **Call Gemini:** `chat = ai_client.aio.chats.create(model='gemini-3.8-flash', history=history)` $\to$ `await chat.send_message(request.message)`.
  4. **Save both turns:** Insert `role="user"` and `role="model"` rows into PostgreSQL and `await db.commit()`.
* **Production Tip:** In real apps, load only the last ~20 messages (`.limit(20)`) or summarize older messages so you don't hit token limits.

---

### 40. Hybrid Search & RRF (`POST /notes/ai/hybrid-search`)

* **Why?** Pure `pgvector` understands *meaning*, **not exact IDs** (e.g., `INV-9042`). Hybrid Search runs **Vector Search** + **Keyword Search (`ILIKE`)** and merges them.
* **Keyword Query Trick:**
  * Split sentence into words (`len >= 3`, strip `?.,!`), build `[title.ilike(...) | content.ilike(...) for w in words]`, and combine with `or_(*conditions)` (`*` unpacks the list).
* **RRF Formula (`Reciprocal Rank Fusion`):**
  ```python
  scores[note.id] = scores.get(note.id, 0) + 1 / (rank + 1)
  ```
  * `rank + 1` avoids `1 / 0` (1st = `1.0`, 2nd = `0.5`, 3rd = `0.33`).
  * `scores.get(note.id, 0)` returns current score (or `0` if unseen). Notes in **both** searches add their scores and jump to #1!
* **Sorting Top 3:**
  ```python
  top_ids = sorted(scores, key=scores.get, reverse=True)[:3]
  top_notes = [notes_by_id[nid] for nid in top_ids]
  ```
  * `key=scores.get` sorts IDs by their **score**, highest first (`reverse=True`).






