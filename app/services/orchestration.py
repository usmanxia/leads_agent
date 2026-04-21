import logging
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.lead import Lead
from app.services.email_service import OutreachService
from app.services.enrichment import ContactEnrichmentService
from app.services.google_places import GooglePlacesClient

logger = logging.getLogger(__name__)


class LeadOrchestrator:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.discovery = GooglePlacesClient()
        self.enrichment = ContactEnrichmentService()
        self.outreach = OutreachService()

    async def search_extract_enrich_store(self, db: Session, service: str, location: str) -> list[Lead]:
        discovered = await self.discovery.search_businesses(service, location)
        saved: list[Lead] = []

        for item in discovered:
            lead = db.query(Lead).filter(Lead.name == item['business_name'], Lead.location == location).first()
            if not lead:
                lead = Lead(
                    name=item['business_name'] or 'Unknown',
                    location=location,
                    address=item.get('address'),
                    phone_numbers=[item['phone_number']] if item.get('phone_number') else [],
                    website=item.get('website'),
                )

            emails, extra_phones = await self.enrichment.enrich(lead.website)
            lead.emails = sorted(set((lead.emails or []) + emails))
            lead.phone_numbers = sorted(set((lead.phone_numbers or []) + extra_phones))
            db.add(lead)
            saved.append(lead)

        db.commit()
        for lead in saved:
            db.refresh(lead)
        return saved

    async def send_outreach(self, db: Session, leads: list[Lead], service: str, cta: str, language: str) -> int:
        sent = 0
        for lead in leads:
            if not lead.emails:
                continue
            body = self.outreach.generate_email(lead, service=service, cta=cta, language=language)
            unsubscribe = f'\n\nTo opt out, reply with "unsubscribe".'
            await self.outreach.send_email(lead.emails[0], f'Quick idea for {lead.name}', body + unsubscribe, lead.id)
            lead.status = 'contacted'
            lead.last_contacted_at = datetime.utcnow()
            db.add(lead)
            sent += 1

        db.commit()
        return sent

    async def run_followups(self, db: Session) -> int:
        cutoff = datetime.utcnow() - timedelta(days=self.settings.follow_up_delay_days)
        leads = (
            db.query(Lead)
            .filter(Lead.status == 'contacted', Lead.last_contacted_at <= cutoff, Lead.follow_up_count < self.settings.max_follow_ups)
            .all()
        )

        for lead in leads:
            if not lead.emails:
                continue
            await self.outreach.send_email(
                lead.emails[0],
                f'Following up: {lead.name}',
                f'Hi {lead.name}, just following up in case this is relevant. Open to a quick chat?',
                lead.id,
            )
            lead.follow_up_count += 1
            lead.last_contacted_at = datetime.utcnow()
            db.add(lead)

        db.commit()
        logger.info('Follow-up run completed. sent=%s', len(leads))
        return len(leads)
