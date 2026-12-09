
from langgraph.graph import StateGraph, START, END
from backend.ai.state import ChatState

from backend.ai.nodes import (
    pdf_retrieval_node,
    chatbot_node,
    memory_extraction_node
)


# Check if PDFs exist for this conversation (used in conditional edge)
def has_pdfs(state: ChatState) -> str:
    """Return 'has_pdfs' if conversation has uploaded PDFs, else 'no_pdfs'"""
    conversation_id = state.get("conversation_id", "")
    if not conversation_id:
        return "no_pdfs"
    from backend.vector_store import has_documents
    return "has_pdfs" if has_documents(conversation_id) else "no_pdfs"


def needs_memory_extraction(state: ChatState) -> bool:
    """Only extract memories if message likely contains personal info"""
    msg = state.get("message", "").strip()
    if not msg:
        return False
    low_effort = ["hello", "hi", "hey", "thanks", "thank you", "ok", "okay"]
    if msg.lower() in low_effort:
        return False
    # Extract if message has first-person statements about learning
    return any(pattern in msg for pattern in [
        "I want to", "I'm learning", "I prefer", "my goal",
        "I like", "I'm interested", "my project"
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
builder.add_conditional_edge(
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
builder.add_conditional_edge(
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
