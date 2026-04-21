import asyncio
import logging
import re
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.config import get_settings

logger = logging.getLogger(__name__)
EMAIL_REGEX = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
PHONE_REGEX = re.compile(r'\+?\d[\d\s\-()]{7,}\d')


class ContactEnrichmentService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.semaphore = asyncio.Semaphore(self.settings.crawl_concurrency)

    async def enrich(self, website: str | None) -> tuple[list[str], list[str]]:
        if not website:
            return [], []

        urls_to_visit = [website]
        emails: set[str] = set()
        phones: set[str] = set()

        async with httpx.AsyncClient(timeout=self.settings.crawl_timeout_seconds, follow_redirects=True) as client:
            html = await self._fetch(client, website)
            if html:
                e, p, extra_urls = self._extract_from_html(html, website)
                emails.update(e)
                phones.update(p)
                urls_to_visit.extend(extra_urls[:2])

            tasks = [self._fetch_and_extract(client, u) for u in urls_to_visit[1:3]]
            for result in await asyncio.gather(*tasks, return_exceptions=True):
                if isinstance(result, tuple):
                    e, p = result
                    emails.update(e)
                    phones.update(p)

        return sorted(emails), sorted(phones)

    async def _fetch(self, client: httpx.AsyncClient, url: str) -> str:
        async with self.semaphore:
            try:
                res = await client.get(url)
                res.raise_for_status()
                return res.text[:350000]
            except Exception as exc:
                logger.warning('Failed to fetch %s: %s', url, exc)
                return ''

    async def _fetch_and_extract(self, client: httpx.AsyncClient, url: str) -> tuple[set[str], set[str]]:
        html = await self._fetch(client, url)
        if not html:
            return set(), set()
        emails, phones, _ = self._extract_from_html(html, url)
        return emails, phones

    def _extract_from_html(self, html: str, base_url: str) -> tuple[set[str], set[str], list[str]]:
        soup = BeautifulSoup(html, 'html.parser')
        text = soup.get_text(' ', strip=True)

        emails = set(EMAIL_REGEX.findall(text))
        phones = set(self._normalize_phone(p) for p in PHONE_REGEX.findall(text))

        urls: list[str] = []
        for a in soup.select('a[href]'):
            href = a['href'].strip()
            if href.lower().startswith('mailto:'):
                emails.add(href.split(':', 1)[1].split('?')[0])
            if any(k in href.lower() for k in ('contact', 'about')):
                absolute = urljoin(base_url, href)
                if self._same_domain(base_url, absolute):
                    urls.append(absolute)
        return {e.lower() for e in emails}, {p for p in phones if p}, urls

    @staticmethod
    def _same_domain(base: str, other: str) -> bool:
        return urlparse(base).netloc == urlparse(other).netloc

    @staticmethod
    def _normalize_phone(raw: str) -> str:
        return re.sub(r'\s+', ' ', raw).strip()
