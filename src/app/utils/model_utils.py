"""Model naming / provider helpers.

This module centralizes a few small utilities used across admin config,
model dispatch, and API validation.

We intentionally keep these helpers dependency-free.
"""

from __future__ import annotations

from typing import Literal


ModelProvider = Literal["openai", "anthropic", "local"]


_ANTHROPIC_MODEL_ALIASES: dict[str, str] = {
    # Claude 3 family (common shorthand -> dated identifiers)
    # NOTE: Some Anthropic accounts/regions do not accept "*-latest" and will return 404.
    "claude-3-opus": "claude-3-opus-20240229",
    "claude-3-sonnet": "claude-3-sonnet-20240229",
    "claude-3-haiku": "claude-3-haiku-20240307",
    # Claude 3.5 family
    "claude-3-5-sonnet": "claude-3-5-sonnet-20241022",
    "claude-3-5-haiku": "claude-3-5-haiku-20241022",

    # Back-compat: map common "*-latest" to dated ids as well
    "claude-3-opus-latest": "claude-3-opus-20240229",
    "claude-3-sonnet-latest": "claude-3-sonnet-20240229",
    "claude-3-haiku-latest": "claude-3-haiku-20240307",
    "claude-3-5-sonnet-latest": "claude-3-5-sonnet-20241022",
    "claude-3-5-haiku-latest": "claude-3-5-haiku-20241022",
}


def normalize_openai_model_name(model_name: str | None) -> str | None:
    """Normalize common OpenAI model name variants.

    Examples:
    - gpt5.1 -> gpt-5.1
    - gpt4o -> gpt-4o

    This is only applied when the name clearly targets GPT family and
    misses the hyphen.
    """

    if not model_name:
        return model_name
    name = str(model_name).strip()

    # Preserve explicit routing prefix if present
    if name.startswith("openai-"):
        inner = name[len("openai-") :]
        inner_norm = normalize_openai_model_name(inner)
        return "openai-" + (inner_norm or "")

    if name.startswith("gpt") and not name.startswith("gpt-"):
        if len(name) > 3 and name[3].isdigit():
            return "gpt-" + name[3:]

    return name


def normalize_anthropic_model_name(model_name: str | None) -> str | None:
    """Normalize common Anthropic (Claude) model name variants.

    Purpose:
    - Allow admins/users to enter common shorthand like "claude-3-opus"
      while we send an Anthropic-supported model identifier ("*-latest").

    Notes:
    - If a fully-qualified model (dated / latest) is provided, we keep it.
    - Preserve explicit routing prefix "anthropic-" if present.
    """

    if not model_name:
        return model_name
    name = str(model_name).strip()

    if name.startswith("anthropic-"):
        inner = name[len("anthropic-") :]
        inner_norm = normalize_anthropic_model_name(inner)
        return "anthropic-" + (inner_norm or "")

    lowered = name.lower()
    mapped = _ANTHROPIC_MODEL_ALIASES.get(lowered)
    return mapped or name


def infer_provider_from_model_name(model_name: str | None) -> ModelProvider:
    """Best-effort provider inference for legacy rows without explicit provider."""

    name = (model_name or "").strip().lower()
    if not name:
        return "openai"

    if "claude" in name or name.startswith("anthropic-"):
        return "anthropic"

    if "llava" in name:
        return "local"

    if name.startswith("gpt") or name.startswith("openai-"):
        return "openai"

    # Default to local for unknown custom identifiers (safer than calling remote)
    return "local"


def normalize_model_name_for_provider(provider: ModelProvider, model_name: str | None) -> str | None:
    """Normalize the stored model_name so it matches the vendor API expectation."""

    if provider == "openai":
        return normalize_openai_model_name(model_name)
    if provider == "anthropic":
        return normalize_anthropic_model_name(model_name)
    return (str(model_name).strip() if model_name is not None else model_name)
