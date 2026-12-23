
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Request
from fastapi.security import OAuth2PasswordBearer
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from jose import JWTError

import uuid
from datetime import timedelta
import os as os_path
import logging

from backend.schemas import ChatRequest, ChatResponse, ConversationSummary
from backend.ai.graph import chatbot_graph
from backend.ai.memory import (
    get_user_memories,
    save_extracted_memories
)
from backend.database import get_db, create_tables, SessionLocal
from backend.models import ChatMessage, UserMemory, User
from backend.pdf_processor import extract_text_from_pdf, split_pages_into_chunks
from backend.vector_store import store_documents, has_documents, search_documents, vector_store
from backend.auth import authenticate_user, create_access_token, get_password_hash, get_current_user, ACCESS_TOKEN_EXPIRE_MINUTES
from backend.database import get_db as get_db_dep

logger = logging.getLogger(__name__)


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


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

@app.get("/auth/me")
def read_current_user(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
):
    """Get current authenticated user."""
    current_user = get_current_user(db, token)
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials"
        )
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
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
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
async def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
):
    current_user = get_current_user(db, token)
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials"
        )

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
        "user_id": current_user.id,
        "history": [
            {
                "role": msg.role,
                "content": msg.content
            }
            for msg in previous_messages
        ],
        "user_memories": user_memories
    }

    # Execute LangGraph (async)
    result = await chatbot_graph.ainvoke(graph_input)

    ai_reply = result["reply"]

    # Save user message
    user_message = ChatMessage(
        conversation_id=conversation_id,
        user_id=current_user.id,
        role="user",
        content=request.message
    )

    # Save assistant message
    assistant_message = ChatMessage(
        conversation_id=conversation_id,
        user_id=current_user.id,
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
        current_user.id,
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
    token: str = Depends(oauth2_scheme)
):
    current_user = get_current_user(db, token)
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials"
        )

    conversation_id = request.conversation_id or str(uuid.uuid4())

    print(f"\n[DIAGNOSTIC /chat/stream]: request.conversation_id={request.conversation_id}, resolved_conv_id={conversation_id}, user_id={current_user.id}, message={request.message}")

    # Verify conversation ownership if conversation_id was provided
    if request.conversation_id:
        # Check if ANY messages exist for this conversation_id (regardless of user)
        existing_any = db.query(ChatMessage).filter(
            ChatMessage.conversation_id == conversation_id
        ).first()

        if existing_any:
            # Conversation exists - verify it belongs to current user
            existing = db.query(ChatMessage).filter(
                ChatMessage.conversation_id == conversation_id,
                ChatMessage.user_id == current_user.id
            ).first()
            if not existing:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found or access denied"
                )
        # If no messages exist for this conversation_id, allow it (new conversation)

    # Retrieve previous messages (user's own)
    previous_messages = db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conversation_id,
        ChatMessage.user_id == current_user.id
    ).order_by(
        ChatMessage.id.desc()
    ).limit(20).all()

    previous_messages.reverse()

    # Retrieve saved memories for this user
    user_memories = get_user_memories(db, current_user.id)

    # Save user message before streaming
    user_message = ChatMessage(
        conversation_id=conversation_id,
        user_id=current_user.id,
        role="user",
        content=request.message
    )

    db.add(user_message)
    db.commit()

    # Prepare LangGraph input
    graph_input = {
        "message": request.message,
        "conversation_id": conversation_id,
        "user_id": current_user.id,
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
                        user_id=current_user.id,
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
                    current_user.id,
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
    token: str = Depends(oauth2_scheme)
):
    """Fetch all conversations for current user."""
    current_user = get_current_user(db, token)
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    # Use subquery to get latest message per conversation
    latest_messages = db.query(
        ChatMessage.conversation_id,
        func.max(ChatMessage.id).label("max_id")
    ).filter(
        ChatMessage.user_id == current_user.id
    ).filter(
        ChatMessage.conversation_id.isnot(None)
    ).group_by(
        ChatMessage.conversation_id
    ).subquery()

    conversations = db.query(ChatMessage).join(
        latest_messages, ChatMessage.id == latest_messages.c.max_id
    ).filter(
        ChatMessage.user_id == current_user.id
    ).order_by(
        ChatMessage.conversation_id
    ).all()

    result = []

    for conversation in conversations:

        conversation_id = conversation.conversation_id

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
    token: str = Depends(oauth2_scheme)
):
    current_user = get_current_user(db, token)
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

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
    token: str = Depends(oauth2_scheme)
):
    current_user = get_current_user(db, token)
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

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


# Upload PDF - re-enabled with full RAG pipeline
@app.post("/upload-pdf")
async def upload_pdf(
    file: UploadFile = File(...),
    conversation_id: str | None = Form(default=None),
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
):
    current_user = get_current_user(db, token)
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials"
        )

    # Generate a unique document_id for this upload
    import uuid
    document_id = str(uuid.uuid4())

    # Validate: if conversation_id provided, verify user owns this conversation
    if conversation_id:
        from backend.models import ChatMessage
        existing = db.query(ChatMessage).filter(
            ChatMessage.conversation_id == conversation_id,
            ChatMessage.user_id == current_user.id
        ).first()
        if not existing:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found or access denied"
            )

    # Extract text from uploaded PDF
    from backend.pdf_processor import extract_text_from_pdf
    import io

    pdf_content = await file.read()
    extract_result = extract_text_from_pdf(io.BytesIO(pdf_content))

    if not extract_result["has_text"]:
        raise HTTPException(
            status_code=400,
            detail="PDF contains no extractable text"
        )

    # Chunk the content using the processor's chunking function
    from backend.pdf_processor import split_pages_into_chunks
    chunks = split_pages_into_chunks(extract_result["pages"])

    # Store in ChromaDB with triple-key metadata (user_id, conversation_id, document_id)
    from backend.vector_store import store_documents
    new_conv_id = conversation_id or str(uuid.uuid4())

    print(f"\n[DIAGNOSTIC /upload-pdf]: filename={file.filename}, conversation_id={conversation_id}, assigned_conv_id={new_conv_id}, user_id={current_user.id}, chunks_count={len(chunks)}")

    n_stored = store_documents(
        chunks=chunks,
        filename=file.filename,
        conversation_id=new_conv_id,
        user_id=current_user.id,
        document_id=document_id
    )

    print(f"[DIAGNOSTIC /upload-pdf]: n_stored={n_stored}")
    from backend.vector_store import has_documents, search_documents
    has_docs = has_documents(new_conv_id, current_user.id)
    print(f"[DIAGNOSTIC /upload-pdf]: immediate has_documents({new_conv_id}, {current_user.id}) = {has_docs}")

    search_res = search_documents("summarize", new_conv_id, current_user.id, strategy="document_wide")
    print(f"[DIAGNOSTIC /upload-pdf]: immediate search_documents count = {len(search_res)}")

    return {
        "message": f"PDF uploaded successfully with {n_stored} chunks",
        "document_id": document_id,
        "conversation_id": new_conv_id,
        "chunks_stored": n_stored
    }


# Fetch all saved user memories
@app.get("/memories")
def get_memories(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
):
    current_user = get_current_user(db, token)
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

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
    token: str = Depends(oauth2_scheme)
):
    current_user = get_current_user(db, token)
    if current_user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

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
