"""Appel au LLM via une API compatible OpenAI (/chat/completions).

Marche avec Groq, OpenAI, Mistral, OpenRouter ou Ollama en local :
il suffit de changer les 3 variables du fichier .env (voir .env.example).
"""
import os

import httpx
from dotenv import load_dotenv

load_dotenv()


class LLMNotConfigured(Exception):
    pass


def ask_llm(messages: list[dict]) -> str:
    base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
    api_key = os.getenv("LLM_API_KEY", "")
    model = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
    if not api_key and "localhost" not in base_url:
        raise LLMNotConfigured("LLM_API_KEY manquante dans .env")

    response = httpx.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
        json={"model": model, "messages": messages, "temperature": 0.2, "max_tokens": 400},
        timeout=45,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"].strip()
