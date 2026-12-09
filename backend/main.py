
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from jose import JWTError

import uuid
import os as os_path

from backend.schemas import ChatRequest, ChatResponse, ConversationSummary
from backend.ai.graph import chatbot_graph
from backend.ai.memory import (
    get_user_memories,
    save_extracted_memories
)
from backend.database import get_db, create_tables, SessionLocal
from backend.models import ChatMessage, UserMemory, User
from backend.pdf_processor import extract_text_from_pdf, split_text_into_chunks
from backend.vector_store import store_documents, has_documents, search_documents, vector_store
from backend.auth import authenticate_user, create_access_token, get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES, get_db as get_db_dep


app = FastAPI(
    title="AI-Powered Distraction-Free Learning Companion",
    description="An AI-powered platform for smarter and distraction-free learning.",
    version="1.0.0"
)


# Authentication configuration
ADMIN_USERNAME = os_path.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os_path.getenv("ADMIN_PASSWORD", "admin123")

# Create tables on startup
create_tables()


# Security
security = HTTPBearer(auto_error=False)


def get_user_token(user_id: str):
    """Create a JWT access token for a user."""
    access_token_expires = ACCESS_TOKEN_EXPIRE_MINUTES * 60
    access_token = create_access_token(
        data={"sub": user_id}, expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return access_token


@app.get("/auth/me")
def read_current_user(current_user: User = Depends(get_current_user)):
    """Get current authenticated user."""
    return {
        "id": current_user.id,
        "username": current_user.username,
    }


@app.post("/auth/register")
def register(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Register a new user."""
    # Check if user already exists
    existing_user = db.query(User).filter(User.username == username).first()
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Username already registered"
        )
    
    # Create new user with hashed password
    hashed_pass = get_password_hash(password)
    new_user = User(
        id=str(uuid.uuid4()),
        username=username,
        hashed_password=hashed_pass
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Create access token
    access_token = get_user_token(new_user.id)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": new_user.id,
            "username": new_user.username
        }
    }


@app.post("/auth/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Login user and get access token."""
    user = authenticate_user(username, password, db)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password"
        )
    
    access_token = get_user_token(user.id)
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username
        }
    }


@app.post("/auth/logout")
def logout(
    current_user: User = Depends(get_current_user)
):
    """Logout user (client should discard token)."""
    return {"message": "Successfully logged out"}


@app.get("/")
def home():
    return {"message": "Learning Companion API is running!"}


# Dependency to get conversation ID from authenticated user's session
def get_conversation_id_from_user(request: Request,
                                   current_user: User = Depends(get_current_user)) -> str:
    """Get or create conversation ID based on user context."""
    # In a full implementation, we'd track user's current conversation
    # For now, return None to let the endpoint create a new one
    return None


# Normal chat endpoint
@app.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    conversation_id = request.conversation_id or str(uuid.uuid4())

    # Retrieve previous messages (user's own)
    previous_messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.user_id == current_user.id  # Will be added later
    ).order_by(
        ChatMessage.id.desc()
    ).limit(20).all()

    previous_messages.reverse()

    # Retrieve saved memories for this user
    user_memories = get_user_memories(db, current_user.id)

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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    conversation_id = request.conversation_id or str(uuid.uuid4())

    # Retrieve previous messages (user's own)
    previous_messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id
    ).order_by(
        ChatMessage.id.desc()
    ).limit(20).all()

    previous_messages.reverse()

    # Retrieve saved memories for this user
    user_memories = get_user_memories(db, current_user.id)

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


# Fetch all conversations for current user
@app.get("/conversations", response_model=list[ConversationSummary])
def get_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    conversations = db.query(ChatMessage).filter(
        ChatMessage.user_id == current_user.id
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
            ChatMessage.user_id == current_user.id,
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


# Fetch messages from a conversation (user's own)
@app.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Verify conversation belongs to current user
    message = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.user_id == current_user.id
    ).first()

    if not message:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found or access denied"
        )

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


# Delete a conversation (user's own)
@app.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Verify conversation belongs to current user
    message = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.user_id == current_user.id
    ).first()

    if not message:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found or access denied"
        )

    db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.user_id == current_user.id
    ).delete(synchronize_session=False)

    db.commit()

    return {
        "message": "Conversation deleted successfully"
    }


# Upload PDF and store its content in Chroma
@app.post("/upload-pdf")
async def upload_pdf(
    file: UploadFile = File(...),
    conversation_id: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if not file.filename.lower().endswith(".pdf"):

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # Verify conversation belongs to current user
    conversation = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.user_id == current_user.id
    ).first()

    if not conversation:
        # Create conversation if it doesn't exist yet (for new uploads)
        conversation = ChatMessage(
            conversation_id=conversation_id,
            user_id=current_user.id,
            role="system",
            content=""
        )
        db.add(conversation)
        db.commit()

    # Sanitize filename to prevent path traversal
    safe_name = f"{uuid4()}_{os_path.basename(file.filename)}"
    file_path = f"uploads/{safe_name}"

    with open(file_path, "wb") as pdf_file:
        pdf_file.write(await file.read())

    # Extract text from PDF
    extracted_text = extract_text_from_pdf(file_path)

    # Split text into chunks
    chunks = split_text_into_chunks(extracted_text)

    # Store chunks in Chroma with user_id and conversation_id
    stored_count = store_documents(
        chunks,
        file.filename,
        conversation_id,
        current_user.id  # Pass user_id for isolation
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
def get_memories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    memories = db.query(UserMemory).filter(
        UserMemory.user_id == current_user.id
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    memory = db.query(UserMemory).filter(
        UserMemory.id == memory_id,
        UserMemory.user_id == current_user.id
    ).first()

    if memory is None:
        raise HTTPException(
            status_code=404,
            detail="Memory not found or access denied"
        )

    db.delete(memory)
    db.commit()

    return {
        "message": "Memory deleted successfully"
    }
