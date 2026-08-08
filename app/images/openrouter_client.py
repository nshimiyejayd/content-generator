import httpx

from app.config.settings import settings


class OpenRouterImageClient:
    """Thin client for OpenRouter's dedicated Image API."""

    def __init__(
            self,
            api_key: str | None = None,
            base_url: str | None = None,
            timeout_seconds: float | None = None,
    ):
        self.api_key = api_key or settings.openrouter_api_key
        self.base_url = (
            base_url or settings.openrouter_base_url
        ).rstrip("/")
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else settings.openrouter_timeout_seconds
        )

    def generate_image(
            self,
            *,
            model: str,
            prompt: str,
            aspect_ratio: str,
            resolution: str,
            output_format: str = "png",
    ) -> bytes:

        if not self.api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is not configured"
            )

        payload = {
            "model": model,
            "prompt": prompt,
            "n": 1,
            "aspect_ratio": aspect_ratio,
            "resolution": resolution,
            "output_format": output_format,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": settings.openrouter_http_referer,
            "X-Title": settings.app_name,
        }

        with httpx.Client(timeout=self.timeout_seconds) as client:
            response = client.post(
                f"{self.base_url}/images",
                json=payload,
                headers=headers,
            )

        if response.status_code >= 400:
            detail = response.text[:500]
            raise RuntimeError(
                f"OpenRouter image API error {response.status_code}: {detail}"
            )

        data = response.json()
        images = data.get("data") or []

        if not images:
            raise RuntimeError(
                "OpenRouter image API returned no image data"
            )

        import base64

        encoded = images[0].get("b64_json")
        if not encoded:
            raise RuntimeError(
                "OpenRouter image API response missing b64_json"
            )

        return base64.b64decode(encoded)
