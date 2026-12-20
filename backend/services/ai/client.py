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

        fallback_models = getattr(settings, "GEMINI_FALLBACK_MODELS", [])
        candidate_models = list(
            dict.fromkeys([settings.GEMINI_MODEL, *fallback_models])
        )
        timeout = httpx.Timeout(
            connect=10.0,
            read=getattr(settings, "GEMINI_TIMEOUT", 25.0),
            write=20.0,
            pool=10.0,
        )
        headers = {"x-goog-api-key": settings.GEMINI_API_KEY}
        retryable_statuses = {404, 429, 500, 502, 503, 504}
        errors = []

        with httpx.Client(timeout=timeout) as client:
            for model in candidate_models:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent"
                )
                generation_config = {
                    "responseMimeType": "application/json",
                    "temperature": 0.2,
                }
                thinking_level = getattr(settings, "GEMINI_THINKING_LEVEL", "")
                if not thinking_level and model.startswith(("gemini-3", "gemini-4")):
                    thinking_level = "LOW"
                if thinking_level:
                    generation_config["thinkingConfig"] = {
                        "thinkingLevel": thinking_level
                    }

                payload = {
                    "system_instruction": {"parts": [{"text": system_instruction}]},
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": generation_config,
                }

                try:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()
                    parts = data["candidates"][0]["content"]["parts"]
                    raw_text = next(
                        (p["text"] for p in parts if not p.get("thought") and "text" in p),
                        parts[0]["text"],
                    )
                    return json.loads(raw_text)
                except httpx.TimeoutException as exc:
                    errors.append(f"{model}: timed out after {timeout.read:.0f}s ({exc})")
                    continue
                except httpx.HTTPStatusError as exc:
                    status_code = exc.response.status_code
                    detail = exc.response.text[:200]
                    errors.append(f"{model}: HTTP {status_code} ({detail})")
                    if status_code in retryable_statuses:
                        continue
                    raise AIServiceError(
                        f"Gemini HTTP {status_code} on {model}: {detail}"
                    ) from exc
                except Exception as exc:
                    raise AIServiceError(
                        f"Gemini request failed on {model}: {exc}"
                    ) from exc

        raise AIServiceError(
            "All Gemini models failed: " + " | ".join(errors)
        )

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