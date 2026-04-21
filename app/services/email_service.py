import logging
from datetime import datetime
from pathlib import Path

import aiosmtplib
from jinja2 import Template
from openai import OpenAI

from app.core.config import get_settings
from app.models.lead import Lead

logger = logging.getLogger(__name__)


class OutreachService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.template_dir = Path(__file__).resolve().parent.parent / 'templates'
        self.client = OpenAI(api_key=self.settings.openai_api_key) if self.settings.openai_api_key else None

    def generate_email(self, lead: Lead, service: str, cta: str, language: str = 'en') -> str:
        if self.client:
            try:
                prompt = (
                    f'Write a concise personalized cold email in {language} to {lead.name}. '
                    f'Service: {service}. CTA: {cta}. Mention their city/address briefly if available.'
                )
                response = self.client.responses.create(model=self.settings.openai_model, input=prompt)
                return response.output_text.strip()
            except Exception as exc:
                logger.warning('LLM generation failed, using template fallback: %s', exc)

        template = Template((self.template_dir / 'cold_email.txt').read_text())
        return template.render(name=lead.name, service=service, cta=cta)

    async def send_email(self, to_email: str, subject: str, body: str, lead_id: int) -> None:
        open_pixel = f"<img src='{self.settings.tracking_base_url}/track/open?lead_id={lead_id}' width='1' height='1' />"
        html_body = body.replace('\n', '<br/>') + '<br/>' + open_pixel

        await aiosmtplib.send(
            message=(
                f'From: {self.settings.from_email}\r\n'
                f'To: {to_email}\r\n'
                f'Subject: {subject}\r\n'
                f'Content-Type: text/html; charset=utf-8\r\n\r\n{html_body}'
            ),
            hostname=self.settings.smtp_host,
            port=self.settings.smtp_port,
            username=self.settings.smtp_username,
            password=self.settings.smtp_password,
            start_tls=True,
        )
        logger.info('Email sent to %s for lead_id=%s at %s', to_email, lead_id, datetime.utcnow().isoformat())
