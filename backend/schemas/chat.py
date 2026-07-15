from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class ChatMessage(BaseModel):
    content: str
    session_id: Optional[int] = None


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    session_id: int
    message: MessageResponse
    bot_reply: str
    profile_complete: bool = False
    recommendations: Optional[List[Any]] = None  # populated when bot auto-generates recs


class SessionResponse(BaseModel):
    id: int
    uuid: str
    title: str
    is_active: bool
    profile_extracted: bool
    created_at: datetime
    message_count: Optional[int] = 0

    class Config:
        from_attributes = True


class ChatHistoryResponse(BaseModel):
    session: SessionResponse
    messages: List[MessageResponse]
