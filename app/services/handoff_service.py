import logging

import httpx

from app.core.config import get_settings
from app.models.lead import Lead
from app.services.email_service import OutreachService

logger = logging.getLogger(__name__)


class HandoffService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.outreach = OutreachService()

    async def notify(self, lead: Lead, reason: str) -> None:
        message = f'Lead {lead.name} (id={lead.id}) requires human handoff. Reason: {reason}'

        if self.settings.handoff_email:
            await self.outreach.send_email(
                to_email=self.settings.handoff_email,
                subject=f'Lead handoff: {lead.name}',
                body=message,
                lead_id=lead.id,
            )

        if self.settings.slack_webhook_url:
            async with httpx.AsyncClient(timeout=10) as client:
                try:
                    await client.post(self.settings.slack_webhook_url, json={'text': message})
                except Exception as exc:
                    logger.warning('Slack webhook failed: %s', exc)
