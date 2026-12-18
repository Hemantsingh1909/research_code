from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

T = TypeVar("T", bound=BaseModel)


@dataclass
class LLMResult:
    parsed: BaseModel
    model: str
    prompt_eval_count: int | None
    eval_count: int | None
    duration_seconds: float
    raw_response: str


class OllamaError(RuntimeError):
    """Raised when Ollama is unavailable or returns an invalid response."""


class OllamaClient:
    """Small dependency-free client for Ollama's local /api/chat endpoint."""

    def __init__(
        self,
        host: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
        timeout: int = 600,
    ) -> None:
        self.host = (host or os.getenv("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self.model = model or os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b")
        self.temperature = (
            float(temperature)
            if temperature is not None
            else float(os.getenv("OLLAMA_TEMPERATURE", "0.1"))
        )
        self.timeout = timeout

    def environment_metadata(self) -> dict[str, object]:
        """Return local Ollama version and installed model digest when available."""
        metadata: dict[str, object] = {"ollama_host": self.host, "model": self.model}
        for endpoint, key in (("/api/version", "ollama_version"), ("/api/tags", "installed_models")):
            request = urllib.request.Request(f"{self.host}{endpoint}", method="GET")
            try:
                with urllib.request.urlopen(request, timeout=10) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                if key == "ollama_version":
                    metadata[key] = payload.get("version")
                else:
                    models = payload.get("models", [])
                    match = next((item for item in models if item.get("name") == self.model), None)
                    metadata["model_digest"] = match.get("digest") if match else None
                    metadata["model_size_bytes"] = match.get("size") if match else None
            except (urllib.error.URLError, json.JSONDecodeError, TimeoutError):
                metadata[key] = None
        return metadata

    def generate(self, system_prompt: str, user_prompt: str, schema: type[T]) -> LLMResult:
        payload = {
            "model": self.model,
            "stream": False,
            "format": schema.model_json_schema(),
            "options": {"temperature": self.temperature},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        request = urllib.request.Request(
            f"{self.host}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise OllamaError(
                f"Cannot reach Ollama at {self.host}. Start Ollama and check the model. Details: {exc}"
            ) from exc
        except (TimeoutError, json.JSONDecodeError) as exc:
            raise OllamaError(f"Ollama request failed: {exc}") from exc

        elapsed = time.perf_counter() - started
        message = body.get("message", {})
        content = message.get("content", "")
        if not content:
            raise OllamaError(f"Ollama returned no message content: {body}")
        try:
            parsed = schema.model_validate_json(content)
        except Exception as exc:  # Pydantic supplies useful validation detail.
            raise OllamaError(f"Structured response did not match {schema.__name__}: {exc}") from exc

        return LLMResult(
            parsed=parsed,
            model=body.get("model", self.model),
            prompt_eval_count=body.get("prompt_eval_count"),
            eval_count=body.get("eval_count"),
            duration_seconds=elapsed,
            raw_response=content,
        )
