from __future__ import annotations

from dataclasses import dataclass

import httpx
from loguru import logger


@dataclass(frozen=True)
class PexelsPhoto:
    id: int
    photographer: str
    photographer_url: str
    url: str
    download_url: str
    width: int
    height: int
    alt: str = ""


class PexelsClient:
    """Thin HTTP client for the Pexels Photos API."""

    def __init__(
            self,
            api_key: str,
            base_url: str = "https://api.pexels.com/v1",
            timeout_seconds: float = 30.0,
    ):
        if not api_key:
            raise ValueError("Pexels API key is required")

        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def search_photos(
            self,
            query: str,
            *,
            per_page: int = 3,
            orientation: str = "landscape",
            page: int = 1,
    ) -> list[PexelsPhoto]:
        params = {
            "query": query,
            "per_page": max(1, min(per_page, 80)),
            "page": max(1, page),
            "orientation": orientation,
        }
        headers = {"Authorization": self.api_key}

        logger.debug(f"Pexels search: query={query!r} per_page={per_page}")

        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.get(
                f"{self.base_url}/search",
                params=params,
                headers=headers,
            )
            response.raise_for_status()
            payload = response.json()

        photos: list[PexelsPhoto] = []
        for item in payload.get("photos", []):
            src = item.get("src") or {}
            download_url = (
                src.get("landscape")
                or src.get("large2x")
                or src.get("large")
                or src.get("original")
            )
            if not download_url:
                continue

            photos.append(
                PexelsPhoto(
                    id=int(item["id"]),
                    photographer=str(item.get("photographer") or "Unknown"),
                    photographer_url=str(item.get("photographer_url") or ""),
                    url=str(item.get("url") or ""),
                    download_url=download_url,
                    width=int(item.get("width") or 0),
                    height=int(item.get("height") or 0),
                    alt=str(item.get("alt") or ""),
                )
            )

        return photos

    def download_bytes(self, url: str) -> bytes:
        with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
            response = client.get(url)
            response.raise_for_status()
            return response.content
