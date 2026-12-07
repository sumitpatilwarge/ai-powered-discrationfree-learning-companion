
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

import uuid

from backend.schemas import ChatRequest, ChatResponse, ConversationSummary
from backend.ai.graph import chatbot_graph
from backend.ai.memory import (
    get_user_memories,
    save_extracted_memories
)
from backend.database import get_db
from backend.models import ChatMessage, UserMemory
from backend.pdf_processor import extract_text_from_pdf, split_text_into_chunks
from backend.vector_store import store_documents


app = FastAPI(
    title="AI-Powered Distraction-Free Learning Companion",
    description="An AI-powered platform for smarter and distraction-free learning.",
    version="1.0.0"
)


# Temporary user ID until authentication is implemented
USER_ID = "local_user"


@app.get("/")
def home():
    return {"message": "Learning Companion API is running!"}


# Normal chat endpoint
@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):

    conversation_id = request.conversation_id or str(uuid.uuid4())

    # Retrieve previous messages
    previous_messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id
    ).order_by(
        ChatMessage.id.desc()
    ).limit(20).all()

    previous_messages.reverse()

    # Retrieve saved memories
    user_memories = get_user_memories(db, USER_ID)

    # Prepare LangGraph input
    graph_input = {
        "message": request.message,
        "conversation_id": conversation_id,
        "history": [
            {
                "role": msg.role,
                "content": msg.content
            }
            for msg in previous_messages
        ],
        "user_memories": user_memories
    }

    # Execute LangGraph
    result = chatbot_graph.invoke(graph_input)

    ai_reply = result["reply"]

    # Save user message
    user_message = ChatMessage(
        conversation_id=conversation_id,
        role="user",
        content=request.message
    )

    # Save assistant message
    assistant_message = ChatMessage(
        conversation_id=conversation_id,
        role="assistant",
        content=ai_reply
    )

    db.add(user_message)
    db.add(assistant_message)
    db.commit()

    # Save newly extracted memories
    extracted_memories = result.get("extracted_memories", [])

    saved_count = save_extracted_memories(
        db,
        USER_ID,
        extracted_memories
    )

    print(f"New memories saved: {saved_count}")

    return ChatResponse(
        reply=ai_reply,
        conversation_id=conversation_id
    )


# Streaming chat endpoint
@app.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    db: Session = Depends(get_db)
):

    conversation_id = request.conversation_id or str(uuid.uuid4())

    # Retrieve previous messages
    previous_messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id
    ).order_by(
        ChatMessage.id.desc()
    ).limit(20).all()

    previous_messages.reverse()

    # Retrieve saved memories
    user_memories = get_user_memories(db, USER_ID)

    # Save user message before streaming
    user_message = ChatMessage(
        conversation_id=conversation_id,
        role="user",
        content=request.message
    )

    db.add(user_message)
    db.commit()

    # Prepare LangGraph input
    graph_input = {
        "message": request.message,
        "conversation_id": conversation_id,
        "history": [
            {
                "role": msg.role,
                "content": msg.content
            }
            for msg in previous_messages
        ],
        "user_memories": user_memories
    }

    # Generate and stream response
    async def generate_response():

        full_reply = ""
        final_state = None
        completed = False

        try:

            async for mode, chunk in chatbot_graph.astream(
                graph_input,
                stream_mode=["custom", "values"]
            ):

                # Receive text chunks for frontend streaming
                if mode == "custom" and isinstance(chunk, str):

                    full_reply += chunk

                    yield chunk

                # Capture updated graph state
                elif mode == "values":

                    final_state = chunk

            # Graph completed successfully
            completed = True

        finally:

            # Save data only after successful graph completion
            if completed:

                if full_reply:

                    assistant_message = ChatMessage(
                        conversation_id=conversation_id,
                        role="assistant",
                        content=full_reply
                    )

                    db.add(assistant_message)
                    db.commit()

                # Retrieve extracted memories
                extracted_memories = []

                if final_state:
                    extracted_memories = final_state.get(
                        "extracted_memories",
                        []
                    )

                # Save extracted memories
                saved_count = save_extracted_memories(
                    db,
                    USER_ID,
                    extracted_memories
                )

                print(f"New memories saved: {saved_count}")

    return StreamingResponse(
        generate_response(),
        media_type="text/plain",
        headers={
            "X-Conversation-ID": conversation_id,
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


# Fetch all conversations
@app.get("/conversations", response_model=list[ConversationSummary])
def get_conversations(db: Session = Depends(get_db)):

    conversations = db.query(
        ChatMessage.conversation_id
    ).filter(
        ChatMessage.conversation_id.isnot(None)
    ).group_by(
        ChatMessage.conversation_id
    ).order_by(
        func.max(ChatMessage.id).desc()
    ).all()

    result = []

    for conversation in conversations:

        conversation_id = conversation[0]

        first_message = db.query(ChatMessage).filter(
            ChatMessage.conversation_id == conversation_id,
            ChatMessage.role == "user"
        ).order_by(
            ChatMessage.id.asc()
        ).first()

        if first_message:

            title = first_message.content[:40]

            result.append({
                "conversation_id": conversation_id,
                "title": title
            })

    return result


# Fetch messages from a conversation
@app.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: str,
    db: Session = Depends(get_db)
):

    messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id
    ).order_by(
        ChatMessage.id.asc()
    ).all()

    return [
        {
            "role": message.role,
            "content": message.content
        }
        for message in messages
    ]


# Delete a conversation
@app.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db)
):

    deleted_count = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id
    ).delete(synchronize_session=False)

    if deleted_count == 0:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    db.commit()

    return {
        "message": "Conversation deleted successfully"
    }


# Upload PDF and store its content in Chroma
@app.post("/upload-pdf")
async def upload_pdf(
    file: UploadFile = File(...),
    conversation_id: str = Form(...)
):

    if not file.filename.lower().endswith(".pdf"):

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    file_path = f"uploads/{file.filename}"

    with open(file_path, "wb") as pdf_file:
        pdf_file.write(await file.read())

    # Extract text from PDF
    extracted_text = extract_text_from_pdf(file_path)

    # Split text into chunks
    chunks = split_text_into_chunks(extracted_text)

    # Store chunks in Chroma with conversation ID
    stored_count = store_documents(
        chunks,
        file.filename,
        conversation_id
    )

    return {
        "message": "PDF uploaded and processed successfully",
        "filename": file.filename,
        "conversation_id": conversation_id,
        "total_chunks": len(chunks),
        "stored_chunks": stored_count
    }


# Fetch all saved user memories
@app.get("/memories")
def get_memories(db: Session = Depends(get_db)):

    memories = db.query(UserMemory).filter(
        UserMemory.user_id == USER_ID
    ).order_by(
        UserMemory.id.desc()
    ).all()

    return [
        {
            "id": memory.id,
            "category": memory.category,
            "content": memory.content
        }
        for memory in memories
    ]


# Delete a saved user memory
@app.delete("/memories/{memory_id}")
def delete_memory(
    memory_id: int,
    db: Session = Depends(get_db)
):

    memory = db.query(UserMemory).filter(
        UserMemory.id == memory_id,
        UserMemory.user_id == USER_ID
    ).first()

    if memory is None:
        raise HTTPException(
            status_code=404,
            detail="Memory not found"
        )

    db.delete(memory)
    db.commit()

    return {
        "message": "Memory deleted successfully"
    }
