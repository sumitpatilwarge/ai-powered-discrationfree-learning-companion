
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class ChatState(TypedDict, total=False):

    # Current user message
    message: str

    # Active conversation
    conversation_id: str

    # User ID for vector store isolation
    user_id: str

    # Previous conversation messages
    history: list[dict[str, str]]

    # User memories
    user_memories: list[dict[str, str]]
    extracted_memories: list[dict[str, str]]

    # LangGraph messages
    messages: Annotated[list[AnyMessage], add_messages]

    # PDF retrieval information
    pdf_context: str
    pdf_sources: list[str]
    source_status: str
    rag_used: bool

    # Final chatbot response
    reply: str
