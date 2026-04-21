import csv
import io

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.lead import Lead
from app.schemas.lead import LeadResponse, OutreachRequest, ProcessRepliesRequest, SearchLeadsRequest
from app.services.orchestration import LeadOrchestrator
from app.services.tracking_service import TrackingService

router = APIRouter()


@router.post('/search-leads', response_model=list[LeadResponse])
async def search_leads(payload: SearchLeadsRequest, db: Session = Depends(get_db)):
    orchestrator = LeadOrchestrator()
    leads = await orchestrator.search_extract_enrich_store(db, payload.service, payload.location)
    return leads


@router.get('/leads', response_model=list[LeadResponse])
def get_leads(status: str | None = Query(default=None), db: Session = Depends(get_db)):
    query = db.query(Lead)
    if status:
        query = query.filter(Lead.status == status)
    return query.order_by(Lead.created_at.desc()).all()


@router.get('/leads/export.csv')
def export_leads_csv(db: Session = Depends(get_db)):
    leads = db.query(Lead).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['id', 'name', 'location', 'emails', 'phone_numbers', 'website', 'status'])
    for lead in leads:
        writer.writerow([
            lead.id,
            lead.name,
            lead.location,
            ';'.join(lead.emails or []),
            ';'.join(lead.phone_numbers or []),
            lead.website or '',
            lead.status,
        ])

    return StreamingResponse(iter([output.getvalue()]), media_type='text/csv', headers={'Content-Disposition': 'attachment; filename=leads.csv'})


@router.post('/send-outreach')
async def send_outreach(payload: OutreachRequest, db: Session = Depends(get_db)):
    leads = db.query(Lead).filter(Lead.id.in_(payload.lead_ids)).all()
    if not leads:
        raise HTTPException(status_code=404, detail='No leads found')

    orchestrator = LeadOrchestrator()
    sent_count = await orchestrator.send_outreach(db, leads, payload.service, payload.cta, payload.language)
    return {'sent_count': sent_count}


@router.post('/process-replies', response_model=LeadResponse)
async def process_replies(payload: ProcessRepliesRequest, db: Session = Depends(get_db)):
    tracker = TrackingService()
    lead = await tracker.process_reply(db, payload.lead_id, payload.reply_text)
    if not lead:
        raise HTTPException(status_code=404, detail='Lead not found')
    return lead


@router.get('/track/open')
def track_open(lead_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if lead and lead.status == 'contacted':
        lead.status = 'opened'
        db.add(lead)
        db.commit()

    pixel = b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02\x4c\x01\x00\x3b'
    return Response(content=pixel, media_type='image/gif')
