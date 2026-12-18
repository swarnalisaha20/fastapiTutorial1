from fastapi import APIRouter,Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from database import get_db,SessionLocal
import models
import schemas
from google import genai
import os
from google.genai import types
from google.genai import errors as genai_errors
from dotenv import load_dotenv
from fastapi import UploadFile, File, APIRouter, Depends, HTTPException
from pypdf import PdfReader
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import io
from fastapi.responses import StreamingResponse
load_dotenv()


router = APIRouter(
    prefix = "/notes",
    tags = ["Notes Apis"]
)


# AI Connection
ai_client=genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

@retry(
        # Try max 3 times
        stop=stop_after_attempt(3),
        # Only retry 5xx server spikes (like 503)
        wait=wait_exponential(multiplier=1, min=2, max=8),
        # Only retry 5xx server spikes (like 503)
        retry=retry_if_exception_type(genai_errors.ServerError),
        # If all 3 fail, raise the final error to our try/except
        reraise=True
)
async def generate_with_retry(prompt_text: str):
    return await ai_client.aio.models.generate_content(
        model='gemini-3.8-flash',
        contents=prompt_text
    )


@router.post("/ai/memory-chat")
async def memory_chat(request: schemas.MemoryChatRequest,db: AsyncSession = Depends(get_db)):
    """Chatbot that remembers conversation history using PostgreSQL."""
    
    # 1. Load previous messages for this session_id from PostgreSQL
    query = (
        select(models.ChatMessage)
        .where(models.ChatMessage.session_id == request.session_id)
        .order_by(models.ChatMessage.id)
    )

    result = await db.execute(query)
    past_messages = result.scalars().all()

    history = [
        types.Content(
            role=msg.role,
            parts=[types.Part.from_text(text=msg.content)]
        )
        for msg in past_messages
    ]

    # 3. Create chat WITH the loaded history
    chat = ai_client.aio.chats.create(
        model='gemini-3.8-flash',
        history=history
    )

    try:
        response = await chat.send_message(request.message)
    except genai_errors.ServerError:
        raise HTTPException(
            status_code=503,
            detail = "AI service is temporarily busy. Please try again in a few seconds."
        )

    ai_reply = response.text.strip()

    # 4. Save both User message and AI reply into PostgreSQL
    db.add(models.ChatMessage(session_id=request.session_id, role="user", content=request.message))
    db.add(models.ChatMessage(session_id=request.session_id,role="model",content=ai_reply))
    await db.commit()

    return {
        "session_id": request.session_id,
        "ai_answer": ai_reply,
        "message_in_session": len(past_messages) + 2
    }


def split_text_into_chunks(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """Splits long text into smaller overlapping chunks for better RAG search"""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap # Move forward, keeping 'overlap' chars from previous chunk
    return chunks


@router.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    """Uploads a PDF, extracts text, chunks it, and saves embeddings into PostgreSQL."""
    
    # 1. Read the uploaded PDF bytes into memory (like file_get_contents in PHP)
    contents = await file.read()
    pdf_reader =  PdfReader(io.BytesIO(contents))

    saved_chunks_count = 0

    # 2. Loop through each page of the PDF
    for page in pdf_reader.pages:
        text = page.extract_text()
        if not text or not text.strip():
            continue

        #split each page into smaller overlapping chunks
        for chunk in split_text_into_chunks(text):
            # 3. Generate 3,072 vector embeddings using the async Gemini client
            embed_resp = await ai_client.aio.models.embed_content(
                model='gemini-embedding-001',
                contents=chunk
            )
            vector = embed_resp.embeddings[0].values

            # 4. Save into document_chunks table
            chunk_entry = models.DocumentChunk(
                filename=file.filename,
                chunk_text=chunk,
                embedding=vector
            )
            db.add(chunk_entry)
            saved_chunks_count += 1

    await db.commit()

    return {
        "message": f"Successfully processed {file.filename}",
        "pages_indexed": saved_chunks_count
    }


@router.post("/ask-pdf")
async def ask_pdf(query_data: schemas.SearchQuery, db: AsyncSession = Depends(get_db)):
    """Asks questions specifically to your uploaded PDF documents using vector search."""

    # ---------------------------------------------------------
    # STEP 1: RETRIEVE (Vector Search in PostgreSQL document_chunks)
    # ---------------------------------------------------------
    # 1a. Turn user question into 3,072 numbers
    question_embed = await ai_client.aio.models.embed_content(
        model='gemini-embedding-001',
        contents=query_data.question
    )
    q_vector = question_embed.embeddings[0].values

    # 1b. Vector search in document_chunks table for top 2 relevant pages/chunks
    query = (
        select(models.DocumentChunk)
        .where(models.DocumentChunk.embedding.isnot(None))
        .order_by(models.DocumentChunk.embedding.cosine_distance(q_vector))
        .limit(2)
    )
    result = await db.execute(query)
    matching_chunks = result.scalars().all()

    if not matching_chunks:
        return {"answer": "No relevant information found in uploaded documents"}

    # ---------------------------------------------------------
    # STEP 2: AUGMENT (Combine user question + retrieved excerpts)
    # ---------------------------------------------------------
    context = "\n\n---\n\n".join(
        [f"Source ({c.filename}):\n{c.chunk_text}" for c in matching_chunks]
    )

    prompt = f"""
    You are an expert document assistant. Answer the user's question using ONLY the following excerpts from their uploaded PDF:

    --- DOCUMENT EXCERPTS ---
    {context}

    --------------------------

    Question: {query_data.question}
    """

    # ---------------------------------------------------------
    # STEP 3: GENERATE (Gemini reads the excerpts and answers!)
    # ---------------------------------------------------------
    # response = await ai_client.aio.models.generate_content(
    #     model='gemini-3.8-flash',
    #     contents=prompt
    # )

    try:
        response = await generate_with_retry(prompt)
    except genai_errors.ServerError:
        raise HTTPException(
            status_code=503,
            detail="AI service is temporarily busy. Please try again in a few second."
        )

    return {
        "question": query_data.question,
        "source": [c.filename for c in matching_chunks],
        "ai_answer": response.text.strip()
    }


@router.post("/ai/hybrid-search")
async def hybrid_search_notes(query_data: schemas.SearchQuery, db: AsyncSession = Depends(get_db)):
    """Hybrid Search: Combines pgvector (meaning) + Keyword Search (exact IDs/words)."""

    # 1. VECTOR SEARCH (Top 5 by meaning)
    q_embed = await ai_client.aio.models.embed_content(
        model='gemini-embedding-001',
        contents=query_data.question
    )
    q_vector = q_embed.embeddings[0].values

    vector_query = (
        select(models.Note)
        .where(models.Note.embedding.isnot(None))
        .order_by(models.Note.embedding.cosine_distance(q_vector))
        .limit(5)
    )
    vector_results = (await db.execute(vector_query)).scalars().all()

    # 2. KEYWORD SEARCH (Top 5 by exact words/IDs like INV-9042)
    words = [w.strip("?.,!") for w in query_data.question.split() if len(w.strip("?.,!")) >= 3]
    keyword_results = []
    if words:
        keyword_conditions = [
            models.Note.title.ilike(f"%{w}%") | models.Note.content.ilike(f"%{w}%")
            for w in words
        ]
        keyword_query = select(models.Note).where(or_(*keyword_conditions)).limit(5)
        keyword_results = (await db.execute(keyword_query)).scalars().all()

    # 3. MERGE BOTH LISTS (Reciprocal Rank Fusion - RRF)
    scores = {}
    notes_by_id = {}

    for rank, note in enumerate(vector_results):
        notes_by_id[note.id] = note
        scores[note.id] = scores.get(note.id, 0) + 1 / (rank + 1)

    for rank, note in enumerate(keyword_results):
        notes_by_id[note.id] = note
        scores[note.id] = scores.get(note.id, 0) + 1 / (rank + 1)

    if not notes_by_id:
        return {"answer": "No relevant notes found."}

    # Sort by highest combined score and take Top 3
    top_ids = sorted(scores, key=scores.get, reverse=True)[:3]
    top_notes = [notes_by_id[nid] for nid in top_ids]

    # 4. GENERATE ANSWER (using our retry helper!)
    context = "\n\n".join([f"Title: {n.title}\nContent: {n.content}" for n in top_notes])
    prompt = f"""
    Answer the user's question using ONLY these notes:
    {context}

    Question: {query_data.question}
    """

    try:
        response = await generate_with_retry(prompt)
    except genai_errors.ServerError:
        raise HTTPException(status_code=503, detail="AI service is temporarily busy. Please try again.")

    return {
        "question": query_data.question,
        "matched_titles": [n.title for n in top_notes],
        "ai_answer": response.text.strip()
    }

#instead of displaying only loading, show the streaming before final answer
@router.post("/ai/chat-stream")
async def chat_stream(request: schemas.PromptRequest):
    """Streams Gemini's answer chunk-by-chunk as it is generated."""

    async def token_generator():
        try:
            # 1. Start the async stream from Gemini
            stream = await ai_client.aio.models.generate_content_stream(
                model='gemini-3.8-flash',
                contents=request.message
            )

            # 2. Loop over each arriving piece and 'yield' it immediately
            async for chunk in stream:
                if chunk.text:
                    yield chunk.text
        except genai_errors.ServerError:
            yield "\n[AI service is temporarily busy. please try again in a few seconds]"

    # 3. Return a StreamingResponse instead of a normal dict
    return StreamingResponse(token_generator(), media_type="text/plain")


#Tool 1: define a regular python function (As our AI Tool)
def get_current_weather(city: str) ->str:
    city_lower = city.lower()
    if "mumbai" in city_lower:
        return "32°C, Sunny and Humid"
    elif "kolkata" in city_lower:
        return "29°C, Partly Cloudy"
    elif "london" in city_lower:
         return "14°C, Rainy and Windy"
    else:
        return f"25°C, Clear skies in {city}"


# Tool 2: Allow AI to save notes
async def save_quick_note(title: str, content:str)->str:
    """Saves a new note to the database with a title and content."""
    async with SessionLocal() as db:
        #generate embedding vector for the new note
        embed_resp = ai_client.models.embed_content(
            model = 'gemini-embedding-001',
            contents = content
        )
        vector = embed_resp.embeddings[0].values

        new_note = models.Note(title=title, content=content, embedding=vector)
        db.add(new_note)
        await db.commit()
        await db.refresh(new_note)
        return f"Successfully saved note #{new_note.id}: '{new_note.title}'"


#Tool 3: Allow AI to search notes in DB
async def search_database_notes(keyword: str) -> str:
    """searches the database notes by keyword or meaning."""
    async with SessionLocal() as db:
        query = select(models.Note).where(
            models.Note.title.ilike(f"%{keyword}%") | models.Note.content.ilike(f"%{keyword}%")
        ).limit(3)
        result = await db.execute(query)
        notes = result.scalars().all()


        if not notes:
            return f"No notes found maching '{keyword}'"

        return "\n".join([f"ID: {n.id} | Title: {n.title} | Content: {n.content}" for n in notes])


@router.post("/ai/autonomus-agent")
async def autonomus_agent(request: schemas.PromptRequest):
    """
    Autonomous AI Agent with 3 tools:
    1. Weather lookup
    2. Note creation in PostgreSQL
    3. Note search in PostgreSQL
    """

    #register all 3 tools with Gemini
    #initialise a chat session (asynchronus)
    chat = ai_client.aio.chats.create(
        model = 'gemini-3.8-flash',
        config = types.GenerateContentConfig(
            system_instruction = (
                "You are a smart personal assistant."
                "You have tools to check weather, save notes to database and search notes."
                "Use the appropriate tool whenever user's request requires it"
                "Be friendly and concise."
            ),
            tools = [get_current_weather, save_quick_note, search_database_notes]
        )
    )

    response = await chat.send_message(request.message)
    return {"agent_response": response.text}

    
#using function tool by AI Agent
@router.post("/ai/agent-chat")
async def agent_chat(request: schemas.PromptRequest):
    #1.create a chat session with tool registered
    #(tool means, register the function in config so that it ca access)
    chat = ai_client.chats.create(
        model = 'gemini-3.8-flash',
        config = types.GenerateContentConfig(
            tools = [get_current_weather]
        )
    )

    #2. send the message using send_message
    response = chat.send_message(request.message)

    return {"ai_answer": response.text}


#get answer bases on stores notes using embedding vector
@router.post("/ai/ask-notes")
async def ask_my_notes(query_data: schemas.SearchQuery, db: AsyncSession=Depends(get_db)):

    # -------------------------------------------------------------
    # STEP 1: RETRIEVE (Vector Search in PostgreSQL)
    # -------------------------------------------------------------
    # 1a. Turn the user's question into 3,072 numbers
    question_embed = ai_client.models.embed_content(
        model='gemini-embedding-001',
        contents=query_data.question
    )
    question_vector = question_embed.embeddings[0].values

    # 1b. Ask PostgreSQL: "Find the 2 notes closest in meaning to this question!"
    query = (
        select(models.Note)
        .where(models.Note.embedding.isnot(None))
        .order_by(models.Note.embedding.cosine_distance(question_vector))
        .limit(2)
    )
    result=await db.execute(query)
    matching_notes = result.scalars().all()

    if not matching_notes:
        return {"answer": "No relevant notes found!"}

    # -------------------------------------------------------------
    # STEP 2: AUGMENT (Combine user question + retrieved notes)
    # -------------------------------------------------------------
    # Build a clean summary of the private notes retrieved from DB
    notes_context = "\n\n".join([f"Title: {n.title}\nContent: {n.content}" for n in matching_notes])

    prompt = f"""
    You are a helpful assistant. Answer the user's question using ONLY the provided private notes below.
    If the answer cannot be found in the notes, say "I cannot find this in your notes."

    --- PRIVATE NOTES FROM DATABASE ---
    {notes_context}
    -----------------------------------

    User Question: {query_data.question}
    """

    # STEP 3: GENERATE (Gemini reads your DB notes and answers!)
    response = ai_client.models.generate_content(
        model='gemini-3.8-flash',
        contents = prompt
    )

    return {
        "question": query_data.question, 
        "retrived_notes": [n.title for n in matching_notes],
        "ai_answe": response.text.strip()
    }

    # {
    # "question": "What automobile issues did I experience?",
    # "retrived_notes": [
    #     "Car Problem",
    #     "Grocery Shopping"
    # ],
    # "ai_answe": "Based on your notes, your vehicle broke down on the highway because the engine overheated."
    # }


#Learning Embedding
@router.post("/ai/embed")
async def create_embadding(request: schemas.SmartNoteCreate):

    #ask google to turn our text into numbers
    respose = ai_client.models.embed_content(
        model='gemini-embedding-001',
        contents=request.content
    )

    #grav the list of numbers
    vector = respose.embeddings[0].values

    return {
        "text": request.content,
        "total_numbers": len(vector),
        #just show the first 5
        "first_5_numbers": vector[:5]
    }


@router.post("/ai/classify-ticket")
async def classify_ticket(request: schemas.SmartNoteCreate):
    #We prepare "Few-shot" examples (showing the AI how to think)
    few_shot_prompt=f"""
You are a senior tech support triage agent. Classify ticktes bases on these examples:

Example 1:
Input: "Where can I download my last months's invoice PDF?"
Output: Urgency=LOW,Department=BILLING, Reason=Normal invoice download request.
Example 2:
Input: "Production database connection refused! All customers are seeing error 500!"
Output: Urgency=CRITICAL, Department=DATABASE, Reason=Production database outage affecting users.
Example 3:
Input: "The submit button has a small typo on the signup page."
Output: Urgency=LOW, Department=BACKEND, Reason=Minor UI typo with no business disruption.

now classify this new customer ticket:
Input: "{request.content}"
"""

    #Force it into our clean Pydantic schema
    ai_config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=schemas.TicketClassification
    )

    response = ai_client.models.generate_content(
        model='gemini-3.8-flash',
        contents=few_shot_prompt,
        config=ai_config
    )

    return {"Ticket": response.text}


@router.post("/ai/analyze")
async def analyze_note(request: schemas.SmartNoteCreate):
    #defining -to return response as json
    #forcing Gemini to use Pydantic schema as JSON
    ai_config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_schema=schemas.NoteAnalysis
    )

    response = ai_client.models.generate_content(
        model='gemini-3.8-flash',
        contents=f"Analyze this text and extract information: {request.content}",
        config=ai_config
    )

    # e.g
    # "content": "I had a terrible day today. My Python code kept throwing 500 errors and my server crashed twice at work."

    # Response body
    # Download
    # {
    # "Analysis": "{\"summery\":\"The user experienced a frustrating day at work due to Python 500 errors and multiple server crashes.\",\"sentiment\":\"Negative\",\"category\":\"Software Development\",\"keyword\":[\"Python\",\"500 errors\",\"server crashed\",\"work\",\"errors\"]}"
    # }


    # response.text is guaranteed to be a valid JSON string!
    return {"Analysis": response.text}

# The AI Route - take simple response from AI
@router.post("/ai/chat")
async def chat_with_ai(request: schemas.PromptRequest):

    #create a secret system instruction
    ai_config = types.GenerateContentConfig(
        system_instruction="You are a grumpy old pirate. You always complain about tge modern internet before answering questions. Use pirate word like 'Arrr' and 'matey'."
    )
    # Send the user's message to the Gemini AI & the the Sectet configaration
    response = ai_client.models.generate_content(
        model = 'gemini-3.8-flash',
        contents=request.message,
        config=ai_config
    )

    # Return the AI's answer back to the user
    return {
        "ai_answer": response.text
    }
# async def chat_with_ai(request: schemas.PromptRequest):

#     # Send the user's message to the Gemini AI
#     response = ai_client.models.generate_content(
#         model = 'gemini-3.8-flash',
#         contents=request.message
#     )

#     # Return the AI's answer back to the user
#     return {
#         "ai_answer": response.text
#     }


@router.post("/smart-notes")
# @app.post("/smart-notes")
async def create_smart_note(request: schemas.SmartNoteCreate, db: AsyncSession = Depends(get_db)):
    prompt = f"Please read this note and generate a short, 3-word title for it. Here is the note {request.content}"    
    ai_response = ai_client.models.generate_content(
        model='gemini-3.8-flash',
        contents = prompt,
    )

    generated_title = ai_response.text.strip()

    new_note = models.Note(title=generated_title, content=request.content)
    db.add(new_note)

    await db.commit()
    await db.refresh(new_note)

    return {
        "message": "Note craeted successfully",
        "note": new_note 
    }


@router.post("/notes/")
async def create_note(note : schemas.NoteCreate, db: AsyncSession = Depends(get_db)):
     # Ask Gemini to generate the 3,072 embedding numbers for the note's content
    embed_response = ai_client.models.embed_content(
        model='gemini-embedding-001',
        contents=note.content
    )

    vector = embed_response.embeddings[0].values
    

    # Save title, content, AND the vector embedding in PostgreSQL!
    #first simple version 
    # without storing embedding, next just added code to store pgembedding
    #here note = NoteCreate like setting how json data should be in request body
    new_note = models.Note(
        title=note.title, 
        content=note.content,
        #-------->our new pgvector column
        embedding=vector
        )

    #e.g.-add to shoping card & save to database(Commit)
    db.add(new_note)
    await db.commit()  #like $note->save() but for await code pauses after commit wait for response
    #to use await, we need to use keyword "async" 
    #Note: only this user's code is waiting. The rest of your web server is still awake and helping other users!

    await db.refresh(new_note)
    return {
        "message": "Note created successfully with AI Vector Embedding!",
        # "note": new_note,
        "id": new_note.id,
        "title": new_note.title,
    }


@router.get("/notes/")
async def get_notes(db: AsyncSession = Depends(get_db)):
    #like Select * from notes
    query = select(models.Note)

    # Execute the query
    result = await db.execute(query)

    #Grab all the results and turn them into a normal list
    notes = result.scalars().all() #scalars helps to redesign data structure
    return {"notes": notes}


@router.get("/notes/{note_id}")
async def get_single_note(note_id:int, db:AsyncSession = Depends(get_db)):
    query = select(models.Note).where(models.Note.id==note_id)
    result = await db.execute(query) #Execute the query

    #Strip the wrapper using scalar and grab just the FIRST note it finds
    note = result.scalar_one_or_none()

    if note is None:
        return {"error": "No data found"}

    return {"note": note}


@router.put("/notes/{note_id}")
async def update_note(note_id: int, update_data:schemas.NoteCreate, db:AsyncSession=Depends(get_db)):
    query = select(models.Note).where(models.Note.id == note_id)
    result =  await db.execute(query)
    note = result.scalar_one_or_none()

    if note is None:
        return {"error": "No data found"}

    #Change the data 
    # (We are borrowing our NoteCreate class to validate the new incoming JSON)
    note.title = update_data.title
    note.content = update_data.content

    # Save the changes to the database
    await db.commit()
    await db.refresh(note)

    return {"message": "Note updated successfully!",
            "note": note}


@router.delete("/notes/{note_id}")
async def delete_note(note_id:int, db:AsyncSession=Depends(get_db)):
    query = select(models.Note).where(models.Note.id == note_id)
    result = await db.execute(query)
    note = result.scalar_one_or_none()

    if note is None:
        return {"error": "No data found"}

    #Tell the shopping cart to delete it
    await db.delete(note)
    # Save the changes to the database
    await db.commit()

    return {"message": "Note deleted successfully!"}