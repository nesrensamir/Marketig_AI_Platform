import json
import httpx
from django.conf import settings


class AIServiceError(RuntimeError):
    """Raised when the AI provider fails or returns invalid JSON."""


class AIService:
    """
    Provider-agnostic LLM client that enforces structured JSON output.
    Supports: 'gemini', 'ollama', and 'mock'.
    """

    def __init__(self, provider: str | None = None):
        self.provider = (provider or settings.AI_PROVIDER).lower()

    def generate_json(
        self,
        prompt: str,
        system_instruction: str = "You are a helpful marketing intelligence assistant. Return valid JSON only.",
        mock_response: dict | None = None,
    ) -> dict:
        if self.provider == "mock":
            return mock_response or {"status": "mock_ok", "message": "Mock AI response"}
        if self.provider == "gemini":
            return self._call_gemini(prompt, system_instruction)
        if self.provider == "ollama":
            return self._call_ollama(prompt, system_instruction)

        raise AIServiceError(f"Unsupported AI_PROVIDER: {self.provider}")

    def _call_gemini(self, prompt: str, system_instruction: str) -> dict:
        if not settings.GEMINI_API_KEY:
            raise AIServiceError("GEMINI_API_KEY is not set in .env")

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "system_instruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.2,
            },
        }
        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(raw_text)
        except Exception as exc:
            raise AIServiceError(f"Gemini request failed: {exc}") from exc

    def _call_ollama(self, prompt: str, system_instruction: str) -> dict:
        url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
        payload = {
            "model": settings.OLLAMA_MODEL,
            "system": system_instruction,
            "prompt": prompt,
            "format": "json",
            "stream": False,
        }
        try:
            with httpx.Client(timeout=60.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
            return json.loads(data["response"])
        except Exception as exc:
            raise AIServiceError(f"Ollama request failed: {exc}") from exc