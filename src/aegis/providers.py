"""Model providers — all free.

1. Demo council (default): three deterministic local responders. Zero keys,
   zero cost, works offline. They analyse the *redacted* text extractively and
   never invent external facts.
2. Ollama: local open-weight models (free) via http://localhost:11434.
3. Any OpenAI-compatible endpoint (e.g. a free-tier key the user already has).
   Optional, never required.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import httpx

from .config import Settings

SYSTEM_PROMPT = (
    "You are a member of the Aegis Council. Answer the user's request using only "
    "the information given. Sensitive data has been replaced with [REDACTED:...] "
    "tokens — never guess or reconstruct redacted values. State uncertainty plainly."
)


@dataclass
class MemberAnswer:
    member: str
    provider: str
    answer: str
    error: str | None = None


def _key_sentences(text: str, limit: int = 3) -> list[str]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.split()) >= 4]
    return sentences[:limit] or [text.strip()[:280]]


def _redaction_note(text: str) -> str:
    tokens = sorted(set(re.findall(r"\[REDACTED:([A-Z_]+):[0-9a-f]{8}\]", text)))
    if not tokens:
        return "No sensitive data was present in the material provided."
    kinds = ", ".join(t.lower().replace("_", " ") for t in tokens)
    return (f"Sensitive data was redacted before analysis ({kinds}), and the redacted "
            "values cannot and should not be reconstructed.")


class DemoAnalyst:
    name, provider = "Analyst", "demo"

    async def answer(self, prompt: str) -> MemberAnswer:
        points = _key_sentences(prompt)
        body = " ".join(points)
        return MemberAnswer(self.name, self.provider,
                            f"Based on the material provided: {body} {_redaction_note(prompt)}")


class DemoSkeptic:
    name, provider = "Skeptic", "demo"

    async def answer(self, prompt: str) -> MemberAnswer:
        points = _key_sentences(prompt, 2)
        body = " ".join(points)
        return MemberAnswer(
            self.name, self.provider,
            f"The material provided states: {body} {_redaction_note(prompt)} "
            "Claims beyond the provided material would need independent evidence "
            "before they should be relied on.")


class DemoSynthesizer:
    name, provider = "Synthesizer", "demo"

    async def answer(self, prompt: str) -> MemberAnswer:
        points = _key_sentences(prompt)
        body = " ".join(points)
        return MemberAnswer(
            self.name, self.provider,
            f"In summary, the material provided says: {body} {_redaction_note(prompt)} "
            "Any action should be based on the verified, non-sensitive parts of the material.")


class OllamaProvider:
    provider = "ollama"

    def __init__(self, model: str, base_url: str, timeout: float):
        self.name, self.model = f"Ollama:{model}", model
        self.base_url, self.timeout = base_url.rstrip("/"), timeout

    async def answer(self, prompt: str) -> MemberAnswer:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                r = await client.post(f"{self.base_url}/api/generate", json={
                    "model": self.model, "stream": False,
                    "prompt": f"{SYSTEM_PROMPT}\n\n{prompt}"})
                r.raise_for_status()
                return MemberAnswer(self.name, self.provider, r.json().get("response", "").strip())
        except Exception as exc:  # noqa: BLE001 - provider failure must not break the council
            return MemberAnswer(self.name, self.provider, "", error=str(exc))


class OpenAICompatProvider:
    provider = "openai-compatible"

    def __init__(self, model: str, base_url: str, api_key: str, timeout: float):
        self.name, self.model = f"API:{model}", model
        self.base_url, self.api_key, self.timeout = base_url.rstrip("/"), api_key, timeout

    async def answer(self, prompt: str) -> MemberAnswer:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                r = await client.post(f"{self.base_url}/chat/completions", headers=headers, json={
                    "model": self.model,
                    "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                 {"role": "user", "content": prompt}]})
                r.raise_for_status()
                return MemberAnswer(self.name, self.provider,
                                    r.json()["choices"][0]["message"]["content"].strip())
        except Exception as exc:  # noqa: BLE001
            return MemberAnswer(self.name, self.provider, "", error=str(exc))


def build_council(settings: Settings) -> list:
    council: list = [DemoAnalyst(), DemoSkeptic(), DemoSynthesizer()]
    for model in settings.ollama_models:
        council.append(OllamaProvider(model, settings.ollama_base_url,
                                      settings.provider_timeout_seconds))
    if settings.openai_compat_base_url:
        for model in settings.openai_compat_models:
            council.append(OpenAICompatProvider(
                model, settings.openai_compat_base_url, settings.openai_compat_api_key,
                settings.provider_timeout_seconds))
    return council
