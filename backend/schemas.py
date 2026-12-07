from pydantic import BaseModel

class ConversationSummary(BaseModel):
    conversation_id: str
    title: str


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    reply: str
    conversation_id: str