import asyncio
import json
import math
import os
import socket
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from dotenv import load_dotenv
from pydantic import ValidationError

from backend.voice.schemas import ModelExtraction


class LLMProviderNotConfigured(RuntimeError):
    """Raised when conversation processing is requested without an LLM provider."""


class LLMProviderConfigurationError(ValueError):
    """Raised when provider environment configuration is invalid."""


class LLMProviderError(RuntimeError):
    """Base error for a configured LLM provider failure."""


class LLMProviderTimeout(LLMProviderError):
    """Raised when the provider request times out."""


class LLMProviderRateLimited(LLMProviderError):
    """Raised when the provider rate limit is exhausted."""


class LLMProviderUnavailable(LLMProviderError):
    """Raised when the provider or configured model is unavailable."""


class LLMProviderInvalidResponse(LLMProviderError):
    """Raised when the provider does not return a valid structured result."""


class LLMProviderRefused(LLMProviderError):
    """Raised when the provider refuses to process a request."""


class StructuredLLMProvider(Protocol):
    async def generate_structured(
        self, *, system_prompt: str, user_prompt: str
    ) -> str:
        """Return a JSON document matching the extraction schema."""


class OllamaStructuredProvider:
    """Local Ollama adapter using JSON Schema-constrained chat output."""

    def __init__(
        self,
        *,
        model: str,
        base_url: str = "http://127.0.0.1:11434",
        timeout_seconds: float = 120.0,
    ) -> None:
        if not model.strip():
            raise LLMProviderNotConfigured("OLLAMA_MODEL must not be empty.")
        if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
            raise LLMProviderConfigurationError(
                "OLLAMA_TIMEOUT_SECONDS must be a finite positive number."
            )

        normalized_url = base_url.strip().rstrip("/")
        try:
            parsed_url = urlsplit(normalized_url)
        except ValueError as error:
            raise LLMProviderConfigurationError(
                "OLLAMA_BASE_URL must be a valid local http(s) URL."
            ) from error
        if (
            parsed_url.scheme not in {"http", "https"}
            or parsed_url.hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed_url.username is not None
            or parsed_url.password is not None
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise LLMProviderConfigurationError(
                "OLLAMA_BASE_URL must be a local http(s) URL without credentials."
            )

        self._model = model.strip()
        self._chat_url = f"{normalized_url}/api/chat"
        self._timeout_seconds = timeout_seconds

    @classmethod
    def from_environment(cls) -> "OllamaStructuredProvider":
        load_dotenv()
        model = os.getenv("OLLAMA_MODEL")
        if not model:
            raise LLMProviderNotConfigured(
                "Set OLLAMA_MODEL to enable the local Ollama provider."
            )

        base_url = os.getenv(
            "OLLAMA_BASE_URL", "http://127.0.0.1:11434"
        )
        try:
            timeout_seconds = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))
        except ValueError as error:
            raise LLMProviderConfigurationError(
                "OLLAMA_TIMEOUT_SECONDS must be numeric."
            ) from error

        return cls(
            model=model,
            base_url=base_url,
            timeout_seconds=timeout_seconds,
        )

    async def generate_structured(
        self, *, system_prompt: str, user_prompt: str
    ) -> str:
        request_payload: dict[str, object] = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "format": ModelExtraction.model_json_schema(),
            "stream": False,
            "options": {"temperature": 0},
        }

        try:
            response_body = await asyncio.to_thread(
                self._post_json, request_payload
            )
        except HTTPError as error:
            if error.code in {408, 504}:
                raise LLMProviderTimeout(
                    "The local Ollama request timed out."
                ) from error
            if error.code == 429:
                raise LLMProviderRateLimited(
                    "The local Ollama server is currently rate limiting requests."
                ) from error
            if error.code in {400, 404} or error.code >= 500:
                raise LLMProviderUnavailable(
                    f"Ollama is unavailable or the configured model is missing "
                    f"(HTTP {error.code}). Verify the model is pulled and the "
                    "Ollama server is running."
                ) from error
            raise LLMProviderError(
                f"Ollama rejected the request (HTTP {error.code})."
            ) from error
        except (TimeoutError, socket.timeout) as error:
            raise LLMProviderTimeout(
                "The local Ollama request timed out."
            ) from error
        except URLError as error:
            if isinstance(error.reason, (TimeoutError, socket.timeout)):
                raise LLMProviderTimeout(
                    "The local Ollama request timed out."
                ) from error
            raise LLMProviderUnavailable(
                "Could not reach the local Ollama server. Start Ollama and "
                "verify OLLAMA_BASE_URL."
            ) from error
        except OSError as error:
            raise LLMProviderUnavailable(
                "Could not reach the local Ollama server. Start Ollama and "
                "verify OLLAMA_BASE_URL."
            ) from error

        try:
            response = json.loads(response_body)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise LLMProviderInvalidResponse(
                "Ollama returned an invalid JSON response."
            ) from error

        if not isinstance(response, dict):
            raise LLMProviderInvalidResponse(
                "Ollama returned an unexpected response shape."
            )
        message = response.get("message")
        if not isinstance(message, dict):
            raise LLMProviderInvalidResponse(
                "Ollama returned no chat message."
            )
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise LLMProviderInvalidResponse(
                "Ollama returned no structured extraction."
            )

        try:
            extraction = ModelExtraction.model_validate_json(content)
        except ValidationError as error:
            raise LLMProviderInvalidResponse(
                "The Ollama response did not match the extraction schema."
            ) from error
        return extraction.model_dump_json()

    def _post_json(self, payload: dict[str, object]) -> bytes:
        request = Request(
            self._chat_url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(request, timeout=self._timeout_seconds) as response:
            return response.read()
