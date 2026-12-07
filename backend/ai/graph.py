
from langgraph.graph import StateGraph, START, END

from backend.ai.state import ChatState

from backend.ai.nodes import (
    pdf_retrieval_node,
    chatbot_node,
    memory_extraction_node
)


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
# WORKFLOW
# -----------------------------

builder.add_edge(
    START,
    "pdf_retrieval"
)

builder.add_edge(
    "pdf_retrieval",
    "chatbot"
)

builder.add_edge(
    "chatbot",
    "memory_extraction"
)

builder.add_edge(
    "memory_extraction",
    END
)


# -----------------------------
# COMPILE GRAPH
# -----------------------------

chatbot_graph = builder.compile()
