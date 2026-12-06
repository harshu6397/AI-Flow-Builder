"""One async client for every LLM provider.

OpenAI, Groq and Mistral all speak the OpenAI chat-completions format, so they
share one code path; Ollama (local models) has its own small adapter. Replies are
cached in Redis when it is configured.
"""
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional

import httpx

from app.core.cache import llm_cache
from app.core.config import settings

PROVIDERS = ("openai", "groq", "mistral", "ollama")

_OPENAI_COMPATIBLE = {
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "mistral": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
}

DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "groq": "llama-3.1-8b-instant",
    "mistral": "mistral-small-latest",
    "ollama": "llama3.2:1b",
}


class LLMError(Exception):
    """A provider call failed; the message is safe to show to the user."""


@dataclass
class LLMResult:
    text: str
    provider: str
    model: str
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    cached: bool = False


def configured_providers() -> List[str]:
    """Providers that have credentials (Ollama needs none)."""
    ready = [p for p, (_, key) in _OPENAI_COMPATIBLE.items() if getattr(settings, key)]
    return ready + ["ollama"]


async def chat(
    provider: str,
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 512,
    timeout: float = 60.0,
) -> LLMResult:
    if provider not in PROVIDERS:
        raise LLMError(f"Unknown provider '{provider}'. Use one of: {', '.join(PROVIDERS)}")
    model = model or DEFAULT_MODELS[provider]

    cache_key = llm_cache.make_key(
        {"p": provider, "m": model, "msgs": messages, "t": temperature, "max": max_tokens}
    )
    hit = await llm_cache.get(cache_key)
    if hit:
        return LLMResult(**{**hit, "cached": True})

    if provider == "ollama":
        result = await _ollama_chat(model, messages, temperature, max_tokens, timeout)
    else:
        result = await _openai_compatible_chat(provider, model, messages, temperature, max_tokens, timeout)

    await llm_cache.set(cache_key, asdict(result))
    return result


async def _openai_compatible_chat(provider, model, messages, temperature, max_tokens, timeout) -> LLMResult:
    base_url, key_name = _OPENAI_COMPATIBLE[provider]
    api_key = getattr(settings, key_name)
    if not api_key:
        raise LLMError(f"{provider} is not configured: set {key_name} in .env")

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )
    except httpx.HTTPError as exc:
        raise LLMError(f"{provider} request failed: {exc.__class__.__name__}") from exc

    if response.status_code != 200:
        raise LLMError(f"{provider} returned {response.status_code}: {_error_message(response)}")

    body = response.json()
    usage = body.get("usage") or {}
    return LLMResult(
        text=body["choices"][0]["message"]["content"] or "",
        provider=provider,
        model=model,
        prompt_tokens=usage.get("prompt_tokens"),
        completion_tokens=usage.get("completion_tokens"),
    )


async def _ollama_chat(model, messages, temperature, max_tokens, timeout) -> LLMResult:
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": False,
                    "options": {"temperature": temperature, "num_predict": max_tokens},
                },
            )
    except httpx.HTTPError as exc:
        raise LLMError(
            f"Could not reach Ollama at {settings.OLLAMA_BASE_URL} ({exc.__class__.__name__})"
        ) from exc

    if response.status_code != 200:
        raise LLMError(f"ollama returned {response.status_code}: {_error_message(response)}")

    body = response.json()
    return LLMResult(
        text=body.get("message", {}).get("content", ""),
        provider="ollama",
        model=model,
        prompt_tokens=body.get("prompt_eval_count"),
        completion_tokens=body.get("eval_count"),
    )


def _error_message(response: httpx.Response) -> str:
    try:
        error = response.json().get("error")
        if isinstance(error, dict):
            return str(error.get("message", error))[:300]
        return str(error or response.text)[:300]
    except ValueError:
        return response.text[:300]
