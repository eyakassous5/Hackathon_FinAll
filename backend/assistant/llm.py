"""Client Ollama local pour les réponses ouvertes du passeport financier."""
import math
import os
from urllib.parse import urlsplit

import httpx
from dotenv import load_dotenv

load_dotenv()


class LLMNotConfigured(Exception):
    pass


def ask_llm(messages: list[dict]) -> str:
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:3b-instruct").strip()
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip().rstrip("/")
    if not model:
        raise LLMNotConfigured("OLLAMA_MODEL ne peut pas être vide.")

    try:
        parsed = urlsplit(base_url)
    except ValueError as error:
        raise LLMNotConfigured("OLLAMA_BASE_URL doit être une URL locale valide.") from error
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
    ):
        raise LLMNotConfigured("OLLAMA_BASE_URL doit désigner Ollama sur la machine locale.")

    try:
        timeout = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "45"))
    except ValueError as error:
        raise LLMNotConfigured("OLLAMA_TIMEOUT_SECONDS doit être un nombre.") from error
    if not math.isfinite(timeout) or timeout <= 0:
        raise LLMNotConfigured("OLLAMA_TIMEOUT_SECONDS doit être positif.")

    body = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.2, "num_predict": 1500},
    }
    response = httpx.post(f"{base_url}/api/chat", json=body, timeout=timeout)
    response.raise_for_status()
    content = (response.json().get("message", {}).get("content") or "").strip()
    if not content:
        raise KeyError("réponse vide du LLM local")
    return content
