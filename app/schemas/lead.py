from datetime import datetime

from pydantic import BaseModel, Field


class SearchLeadsRequest(BaseModel):
    service: str = Field(min_length=2)
    location: str = Field(min_length=2)


class OutreachRequest(BaseModel):
    lead_ids: list[int]
    service: str
    cta: str = 'Are you open to a quick 15-minute call next week?'
    language: str = 'en'


class ProcessRepliesRequest(BaseModel):
    lead_id: int
    reply_text: str


class LeadResponse(BaseModel):
    id: int
    name: str
    location: str
    address: str | None
    phone_numbers: list[str]
    emails: list[str]
    website: str | None
    status: str
    last_contacted_at: datetime | None
    follow_up_count: int
    created_at: datetime

    class Config:
        from_attributes = True
