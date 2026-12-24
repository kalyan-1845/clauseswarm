"""Optional BYO free-tier LLM adapter (Gemini / Groq / OpenRouter) with retries.

ClauseSwarm works 100% deterministically offline without any API key. When a
user supplies a key via environment variable or request parameter, this adapter
adds narrative legal synthesis over the verified cross-reference conflicts.
"""

from __future__ import annotations

import os
import time
from typing import Any

import httpx


def _call_with_retry(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout_s: float = 20.0,
    attempts: int = 2,
) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            with httpx.Client(timeout=timeout_s) as client:
                response = client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                return response.json()
        except Exception as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"LLM request failed after {attempts} attempts: {last_error}")


def synthesize_with_llm(
    prompt: str,
    provider: str = "auto",
    api_key: str | None = None,
) -> dict[str, Any]:
    """Generate an optional narrative summary using Gemini, Groq, or OpenRouter.

    Falls back gracefully with an explanatory note when no key is configured or
    an upstream provider returns a rate-limit/network error.
    """
    gemini_key = api_key if provider == "gemini" else os.getenv("GEMINI_API_KEY", "")
    groq_key = api_key if provider == "groq" else os.getenv("GROQ_API_KEY", "")
    openrouter_key = api_key if provider == "openrouter" else os.getenv("OPENROUTER_API_KEY", "")

    if provider in ("auto", "gemini") and gemini_key:
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        try:
            data = _call_with_retry(
                url,
                headers={"Content-Type": "application/json", "x-goog-api-key": gemini_key},
                payload={"contents": [{"parts": [{"text": prompt}]}]},
            )
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return {"used_llm": True, "provider": "gemini", "model": model, "summary": text}
        except Exception as exc:
            return {"used_llm": False, "provider": "gemini", "error": str(exc), "summary": ""}

    if provider in ("auto", "groq") and groq_key:
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        try:
            data = _call_with_retry(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                payload={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2},
            )
            text = data["choices"][0]["message"]["content"]
            return {"used_llm": True, "provider": "groq", "model": model, "summary": text}
        except Exception as exc:
            return {"used_llm": False, "provider": "groq", "error": str(exc), "summary": ""}

    if provider in ("auto", "openrouter") and openrouter_key:
        model = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free")
        try:
            data = _call_with_retry(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={"Authorization": f"Bearer {openrouter_key}", "Content-Type": "application/json"},
                payload={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2},
            )
            text = data["choices"][0]["message"]["content"]
            return {"used_llm": True, "provider": "openrouter", "model": model, "summary": text}
        except Exception as exc:
            return {"used_llm": False, "provider": "openrouter", "error": str(exc), "summary": ""}

    return {
        "used_llm": False,
        "provider": "offline-deterministic",
        "summary": "No LLM key configured — deterministic ClaimRegistry cross-reference graph executed cleanly.",
    }
