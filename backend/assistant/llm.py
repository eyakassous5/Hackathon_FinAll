"""Appel au LLM via une API compatible OpenAI (/chat/completions).

Marche avec Groq, OpenAI, Gemini, Mistral, OpenRouter ou Ollama en local :
il suffit de changer les 3 variables du fichier .env (voir .env.example).
"""
import os
import time

import httpx
from dotenv import load_dotenv

load_dotenv()


class LLMNotConfigured(Exception):
    pass


def ask_llm(messages: list[dict]) -> str:
    base_url = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1").strip().rstrip("/")
    api_key = os.getenv("LLM_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "openai/gpt-oss-120b").strip()
    if not api_key and "localhost" not in base_url:
        raise LLMNotConfigured("LLM_API_KEY manquante dans .env")

    body = {"model": model, "messages": messages, "temperature": 0.2, "max_tokens": 1500}
    # Les modèles gpt-oss "réfléchissent" avant de répondre, et cette réflexion consomme
    # des tokens : on la garde courte pour des réponses rapides et jamais coupées.
    if "gpt-oss" in model:
        body["reasoning_effort"] = "low"

    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    response = httpx.post(f"{base_url}/chat/completions", headers=headers, json=body, timeout=45)

    # 429 = trop de requêtes (limite du plan gratuit), 5xx = serveur surchargé :
    # on attend le délai demandé (10 s maximum) et on réessaie une fois.
    if response.status_code == 429 or response.status_code >= 500:
        try:
            wait = float(response.headers.get("retry-after", 3))
        except ValueError:
            wait = 3.0
        print(f"[LLM] Erreur {response.status_code}, nouvel essai dans {min(wait, 10):.0f} s…")
        time.sleep(min(wait, 10))
        response = httpx.post(f"{base_url}/chat/completions", headers=headers, json=body, timeout=45)

    if response.status_code >= 400:
        # Affiche la vraie raison dans la fenêtre du backend (clé refusée, modèle inconnu…)
        print(f"[LLM] Erreur {response.status_code} : {response.text[:300]}")
    response.raise_for_status()
    content = (response.json()["choices"][0]["message"].get("content") or "").strip()
    if not content:
        raise KeyError("réponse vide du LLM")
    return content
