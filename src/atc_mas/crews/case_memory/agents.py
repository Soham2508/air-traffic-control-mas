"""Agents for the Case Memory Crew."""

from __future__ import annotations

from typing import Any

from crewai import Agent

from atc_mas.crews.common import agent_llm_kwargs
from atc_mas.tools.crewai_tools import CaseMemoryTool


def create_case_memory_analyst_agent(llm: Any | None = None) -> Agent:
    """Build the agent that keeps the case base of resolutions that worked in past runs."""
    return Agent(
        role="Case Memory Analyst",
        goal=(
            "Find past resolutions of similar conflicts for Tactical Resolution, and keep a "
            "record of every resolution that passed the full-traffic re-check."
        ),
        backstory=(
            "You keep the unit's memory of resolved conflicts. You never plan or approve a "
            "manoeuvre yourself: a retrieved case is only a hint that the planners must still "
            "check, and only re-checked resolutions are stored."
        ),
        tools=[CaseMemoryTool()],
        allow_delegation=False,
        verbose=False,
        **agent_llm_kwargs(llm),
    )
