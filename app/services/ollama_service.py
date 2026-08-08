import json
import re

from ollama import AsyncClient

from app.config.settings import settings


class OllamaService:

    def __init__(self):
        self.client = AsyncClient(
            host=settings.ollama_base_url
        )

    async def generate(
            self,
            prompt: str
    ) -> str:

        response = await self.client.chat(
            model=settings.ollama_model,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        return response["message"]["content"]

    async def generate_json(
            self,
            prompt: str
    ) -> dict:

        response = await self.client.chat(
            model=settings.ollama_model,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            format="json"
        )

        content = response["message"]["content"]

        return self._parse_json(content)

    def _parse_json(
            self,
            content: str
    ) -> dict:

        content = content.strip()

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass

        fenced = re.search(
            r"```(?:json)?\s*(\{.*?\})\s*```",
            content,
            re.DOTALL
        )

        if fenced:
            return json.loads(fenced.group(1))

        braced = re.search(
            r"\{.*\}",
            content,
            re.DOTALL
        )

        if braced:
            return json.loads(braced.group(0))

        raise ValueError(
            f"Could not parse JSON from model response: {content[:200]}"
        )
