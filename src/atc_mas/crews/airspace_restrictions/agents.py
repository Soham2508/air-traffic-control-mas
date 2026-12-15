"""Agents for the Airspace Restrictions Crew."""

from __future__ import annotations

from typing import Any

from crewai import Agent

from atc_mas.crews.common import agent_llm_kwargs


def create_restrictions_analyst_agent(llm: Any | None = None) -> Agent:
    """Build the specialist that checks plans against active airspace restrictions."""
    return Agent(
        role="Restrictions Analyst",
        goal=(
            "Identify flights that enter restricted waypoints, edges, or flight levels during "
            "an active time window."
        ),
        backstory=(
            "You are an airspace-constraints specialist. You distinguish restrictions on "
            "airspace elements from conflicts between aircraft."
        ),
        allow_delegation=False,
        verbose=False,
        **agent_llm_kwargs(llm),
    )
