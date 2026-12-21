"""Configuration via environment variables. Everything works with zero config."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _csv(name: str) -> list[str]:
    return [v.strip() for v in os.getenv(name, "").split(",") if v.strip()]


@dataclass
class Settings:
    host: str = field(default_factory=lambda: os.getenv("AEGIS_HOST", "0.0.0.0"))
    port: int = field(default_factory=lambda: int(os.getenv("AEGIS_PORT", "8000")))
    # redact (default) | block | flag — what to do when critical secrets are found in input
    policy_mode: str = field(default_factory=lambda: os.getenv("AEGIS_POLICY_MODE", "redact").lower())
    api_key: str = field(default_factory=lambda: os.getenv("AEGIS_API_KEY", ""))
    vault_key: str = field(default_factory=lambda: os.getenv("AEGIS_VAULT_KEY", ""))
    signing_secret: str = field(
        default_factory=lambda: os.getenv("AEGIS_SIGNING_SECRET", "aegis-dev-secret-change-me")
    )
    audit_db: str = field(default_factory=lambda: os.getenv("AEGIS_AUDIT_DB", "aegis_audit.db"))
    rate_limit_per_minute: int = field(
        default_factory=lambda: int(os.getenv("AEGIS_RATE_LIMIT_PER_MINUTE", "60"))
    )
    max_prompt_chars: int = field(
        default_factory=lambda: int(os.getenv("AEGIS_MAX_PROMPT_CHARS", "20000"))
    )
    consensus_threshold: float = field(
        default_factory=lambda: float(os.getenv("AEGIS_CONSENSUS_THRESHOLD", "0.34"))
    )
    # Optional free model providers (never required)
    ollama_base_url: str = field(
        default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    )
    ollama_models: list[str] = field(default_factory=lambda: _csv("OLLAMA_MODELS"))
    openai_compat_base_url: str = field(default_factory=lambda: os.getenv("OPENAI_COMPAT_BASE_URL", ""))
    openai_compat_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_COMPAT_API_KEY", ""))
    openai_compat_models: list[str] = field(default_factory=lambda: _csv("OPENAI_COMPAT_MODELS"))
    provider_timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("AEGIS_PROVIDER_TIMEOUT_SECONDS", "60"))
    )


def get_settings() -> Settings:
    return Settings()
