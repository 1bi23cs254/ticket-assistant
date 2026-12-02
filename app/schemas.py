from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TicketCreate(BaseModel):
    """What a client sends to create a ticket."""

    model_config = ConfigDict(str_strip_whitespace=True)

    subject: str | None = Field(default=None, max_length=500)
    body: str = Field(min_length=1, max_length=10000)


class TicketOut(BaseModel):
    """What the API sends back."""

    ticket_id: int
    subject: str | None = None
    body: str
    predicted_queue: str
    queue_confidence: float | None = None
    ai_urgency: str | None = None
    ai_urgency_reason: str | None = None
    ai_summary: str | None = None
    ai_reply: str | None = None
    created_at: datetime
