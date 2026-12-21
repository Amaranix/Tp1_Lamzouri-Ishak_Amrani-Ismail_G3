"""Client LLM unique : Ollama en local ou toute API compatible OpenAI.

La cible est choisie par .env :
    LLM_BASE_URL=http://localhost:11434/v1   LLM_API_KEY=ollama   LLM_MODEL=qwen2.5:3b
ou  LLM_BASE_URL=https://api.openai.com/v1  LLM_API_KEY=sk-...   LLM_MODEL=gpt-4o-mini
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

from dotenv import load_dotenv
from openai import DefaultHttpxClient, OpenAI

load_dotenv()  # lit .env s'il existe ; ne remplace pas les variables déjà définies


@dataclass
class LLMConfig:
    base_url: str = field(default_factory=lambda: os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"))
    api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", "ollama"))
    model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "qwen2.5:3b"))
    temperature: float = field(default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0")))
    max_tokens: int = field(default_factory=lambda: int(os.getenv("LLM_MAX_TOKENS", "512")))
    timeout: float = field(default_factory=lambda: float(os.getenv("LLM_TIMEOUT", "120")))

    @property
    def is_local(self) -> bool:
        """Vrai si la requête ne sort pas de la machine (voir section 5.5)."""
        url = urlsplit(self.base_url)
        return url.scheme in {"http", "https"} and url.hostname in {"localhost", "127.0.0.1", "::1"}


class LLMClient:
    """Enveloppe minimale autour du SDK openai. Une méthode : chat()."""

    def __init__(self, config: LLMConfig | None = None, *, local_only: bool = False) -> None:
        self.config = config or LLMConfig()
        if local_only and not self.config.is_local:
            raise ValueError("Le RAG du cours exige une URL Ollama locale.")
        self._client = OpenAI(
            base_url=self.config.base_url,
            api_key=self.config.api_key,   # Ollama ignore la valeur mais le SDK l'exige
            timeout=self.config.timeout,
            max_retries=0 if self.config.is_local else 2,
            http_client=(
                DefaultHttpxClient(trust_env=False, follow_redirects=False)
                if self.config.is_local else None
            ),
        )
        self.last_latency_s: float = 0.0
        self.last_usage: dict = {}

    def chat(
        self, system: str, user: str, *, json_mode: bool = False,
        schema: dict[str, Any] | None = None,
    ) -> str:
        """Envoie un couple (consigne système, message utilisateur) et renvoie le texte."""
        t0 = time.perf_counter()
        resp = self._client.chat.completions.create(
            model=self.config.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            response_format=(
                {"type": "json_schema", "json_schema": {"name": "reponse", "schema": schema}}
                if schema is not None else
                {"type": "json_object"} if json_mode else {"type": "text"}
            ),
        )
        self.last_latency_s = time.perf_counter() - t0
        u = resp.usage
        self.last_usage = {
            "prompt_tokens": getattr(u, "prompt_tokens", 0),
            "completion_tokens": getattr(u, "completion_tokens", 0),
        }
        return resp.choices[0].message.content or ""
