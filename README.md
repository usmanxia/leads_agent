# Autonomous Lead Generation & Outreach System

Production-style FastAPI backend that discovers leads, enriches contacts, sends personalized outreach, tracks engagement, automates follow-ups, and hands off qualified leads to humans.

## Folder Structure

```text
app/
  api/routes/leads.py            # REST API endpoints
  core/config.py                 # environment settings
  core/database.py               # SQLAlchemy engine/session/base
  core/logging.py                # app logging config
  models/lead.py                 # Lead ORM model
  schemas/lead.py                # Pydantic request/response schemas
  services/google_places.py      # Lead Discovery module (Google Places API)
  services/enrichment.py         # Async website contact enrichment
  services/email_service.py      # LLM email generation + SMTP sending
  services/tracking_service.py   # Reply parsing and status updates
  services/handoff_service.py    # Human handoff (email + Slack)
  services/orchestration.py      # End-to-end pipeline orchestration
  templates/cold_email.txt       # default cold email template
  templates/followup_email.txt   # default follow-up template
  workers/scheduler.py           # scheduled follow-up job
  main.py                        # app bootstrap
.env.example
requirements.txt
README.md
```

## Features Implemented

1. **Lead Discovery Module**
   - Uses official Google Places Text Search API.
   - Handles pagination via `nextPageToken`.
   - Extracts name, address, phone, website.

2. **Contact Enrichment Module**
   - Async website crawling using `httpx` + `BeautifulSoup`.
   - Extracts emails (`mailto` + regex) and phone numbers.
   - Concurrency limits and request timeout for safe crawling.

3. **Data Storage**
   - PostgreSQL via SQLAlchemy.
   - Lead schema includes status, contact channels, timestamps, follow-up counters.

4. **Email Outreach Module**
   - Personalized email generation via OpenAI Responses API (fallback template if unavailable).
   - SMTP delivery (`aiosmtplib`).
   - Unsubscribe language included for compliance.

5. **Engagement Tracking**
   - Open tracking via 1x1 pixel endpoint `/track/open`.
   - Reply processing endpoint to classify lead:
     - `materialized`
     - `not_materialized`
     - `unsubscribed`

6. **Follow-Up Automation**
   - APScheduler background job executes every 24h.
   - Sends follow-up after configurable delay.
   - Stops at configurable max follow-ups.

7. **Human Handoff**
   - On positive reply, automation stops and notifies:
     - human email
     - Slack webhook

8. **Bonus**
   - CSV export endpoint (`GET /leads/export.csv`)
   - Multi-language outreach input (`language` field)

## API Endpoints

- `POST /search-leads`
- `GET /leads`
- `GET /leads/export.csv`
- `POST /send-outreach`
- `POST /process-replies`
- `GET /track/open`
- `GET /healthz`

## Quickstart

1. Create environment:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Start PostgreSQL (example):

```bash
docker run --name leads-postgres -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=leads_agent -p 5432:5432 -d postgres:16
```

3. Configure env:

```bash
cp .env.example .env
# fill GOOGLE_PLACES_API_KEY, SMTP_*, and optionally OPENAI_API_KEY, SLACK_WEBHOOK_URL
```

4. Run API:

```bash
uvicorn app.main:app --reload
```

## Example Requests

Search and enrich leads:

```bash
curl -X POST http://localhost:8000/search-leads \
  -H 'Content-Type: application/json' \
  -d '{"service":"data recovery","location":"USA"}'
```

Send outreach:

```bash
curl -X POST http://localhost:8000/send-outreach \
  -H 'Content-Type: application/json' \
  -d '{"lead_ids":[1,2],"service":"data recovery","cta":"Open to a short call?","language":"en"}'
```

Process reply:

```bash
curl -X POST http://localhost:8000/process-replies \
  -H 'Content-Type: application/json' \
  -d '{"lead_id":1,"reply_text":"Yes, interested"}'
```

## Compliance Notes

- Uses official APIs for discovery (no prohibited map scraping).
- Add privacy policy and legal basis before production outreach in regulated regions.
- Keep unsubscribe handling active and suppress unsubscribed leads.
- Store processing logs for auditability.
