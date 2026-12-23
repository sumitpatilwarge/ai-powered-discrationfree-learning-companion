
from langgraph.graph import StateGraph, START, END
from backend.ai.state import ChatState
from backend.vector_store import has_documents

from backend.ai.nodes import (
    pdf_retrieval_node,
    chatbot_node,
    memory_extraction_node
)


# Check if PDFs exist for this conversation (used in conditional edge)
def has_pdfs(state: ChatState) -> str:
    """Check if PDFs exist for this user's conversation in ChromaDB.

    Returns 'has_pdfs' if documents exist for (user_id, conversation_id),
    otherwise returns 'no_pdfs'.
    """
    user_id = state.get("user_id", "")
    conversation_id = state.get("conversation_id", "")
    print(f"\n[DIAGNOSTIC has_pdfs edge]: conversation_id={conversation_id}, user_id={user_id}")
    if not user_id or not conversation_id:
        return "no_pdfs"
    exists = has_documents(conversation_id, user_id)
    print(f"[DIAGNOSTIC has_pdfs edge]: has_documents result = {exists}")
    if exists:
        return "has_pdfs"
    return "no_pdfs"


def needs_memory_extraction(state: ChatState) -> bool:
    """Only extract memories if message likely contains personal info"""
    msg = state.get("message", "").strip()
    if not msg:
        return False
    low_effort = ["hello", "hi", "hey", "thanks", "thank you", "ok", "okay"]
    if msg.lower() in low_effort:
        return False
    # Extract if message has personal information (name, preferences, goals, etc.)
    lowered = msg.lower()
    return any(pattern in lowered for pattern in [
        "my name", "i am", "i'm", "called", "name is",
        "i want to", "i'm learning", "i prefer", "my goal",
        "i like", "i'm interested", "my project",
        "my favorite", "i am from", "i'm from"
    ])


# Create graph
builder = StateGraph(ChatState)


# -----------------------------
# NODES
# -----------------------------

builder.add_node(
    "pdf_retrieval",
    pdf_retrieval_node
)

builder.add_node(
    "chatbot",
    chatbot_node
)

builder.add_node(
    "memory_extraction",
    memory_extraction_node
)


# -----------------------------
# WORKFLOW with CONDITIONAL EDGES
# -----------------------------

# Start: Go to pdf_retrieval ONLY if PDFs exist for this conversation
builder.add_conditional_edges(
    START,
    has_pdfs,
    {
        "has_pdfs": "pdf_retrieval",
        "no_pdfs": "chatbot"
    }
)

# After pdf_retrieval, always go to chatbot
builder.add_edge("pdf_retrieval", "chatbot")

# After chatbot, conditionally go to memory_extraction ONLY if message needs it
builder.add_conditional_edges(
    "chatbot",
    needs_memory_extraction,
    {
        True: "memory_extraction",
        False: END
    }
)

# After memory_extraction, end
builder.add_edge("memory_extraction", END)


# -----------------------------
# COMPILE GRAPH
# -----------------------------

chatbot_graph = builder.compile()
