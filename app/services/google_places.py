import asyncio
import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class GooglePlacesClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = 'https://places.googleapis.com/v1/places:searchText'

    async def search_businesses(self, service: str, location: str) -> list[dict[str, Any]]:
        if not self.settings.google_places_api_key:
            raise ValueError('GOOGLE_PLACES_API_KEY is required')

        query = f'{service} in {location}'
        page_token = None
        pages = 0
        results: list[dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=30) as client:
            while pages < self.settings.google_places_max_pages:
                payload: dict[str, Any] = {'textQuery': query, 'pageSize': 20}
                if page_token:
                    payload['pageToken'] = page_token

                headers = {
                    'X-Goog-Api-Key': self.settings.google_places_api_key,
                    'X-Goog-FieldMask': (
                        'places.displayName,places.formattedAddress,places.nationalPhoneNumber,'
                        'places.internationalPhoneNumber,places.websiteUri,nextPageToken'
                    ),
                }
                response = await client.post(self.base_url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()

                places = data.get('places', [])
                for place in places:
                    results.append(
                        {
                            'business_name': place.get('displayName', {}).get('text', ''),
                            'address': place.get('formattedAddress'),
                            'phone_number': place.get('nationalPhoneNumber') or place.get('internationalPhoneNumber'),
                            'website': place.get('websiteUri'),
                        }
                    )

                page_token = data.get('nextPageToken')
                pages += 1
                if not page_token:
                    break

                await asyncio.sleep(self.settings.google_places_page_delay_seconds)

        logger.info('Discovered %s businesses for %s', len(results), query)
        return results
