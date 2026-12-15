"""Helpers shared by the crew factories."""

from __future__ import annotations

import os
from typing import Any

from crewai import LLM

from atc_mas.config import get_llm_model


def agent_llm_kwargs(llm: Any | None = None) -> dict[str, Any]:
    """Return ``{"llm": ...}`` if an LLM is given or configured, else ``{}``.

    With ``{}`` CrewAI falls back to its own environment-based default. No
    provider or model name is hard-coded here.
    """
    chosen = llm if llm is not None else get_llm_model()
    base_url = os.getenv("OPENAI_BASE_URL") or os.getenv("OPENAI_API_BASE")
    if isinstance(chosen, str) and chosen.startswith("openai/") and base_url:
        # CrewAI only sends a non-OpenAI model name to an OpenAI-compatible
        # endpoint when base_url is passed explicitly, not when it is only in the env.
        chosen = LLM(model=chosen, base_url=base_url)
    return {"llm": chosen} if chosen is not None else {}
