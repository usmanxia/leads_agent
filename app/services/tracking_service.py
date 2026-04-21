from datetime import datetime

from sqlalchemy.orm import Session

from app.models.lead import Lead
from app.services.handoff_service import HandoffService


class TrackingService:
    def __init__(self) -> None:
        self.handoff = HandoffService()

    async def process_reply(self, db: Session, lead_id: int, reply_text: str) -> Lead | None:
        lead = db.query(Lead).filter(Lead.id == lead_id).first()
        if not lead:
            return None

        normalized = reply_text.lower()
        if any(word in normalized for word in ('yes', 'interested', 'call', 'meeting')):
            lead.status = 'materialized'
            await self.handoff.notify(lead, reason='positive_reply')
        elif any(word in normalized for word in ('unsubscribe', 'stop', 'remove')):
            lead.status = 'unsubscribed'
        else:
            lead.status = 'not_materialized'

        lead.last_contacted_at = datetime.utcnow()
        db.add(lead)
        db.commit()
        db.refresh(lead)
        return lead
