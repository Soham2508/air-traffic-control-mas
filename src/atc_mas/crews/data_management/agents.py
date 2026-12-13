"""Agents for the Data Management Crew."""

from __future__ import annotations

from typing import Any

from crewai import Agent

from atc_mas.crews.common import agent_llm_kwargs


def create_airspace_loader_agent(llm: Any | None = None) -> Agent:
    """Build the agent responsible for loading airspace data."""
    return Agent(
        role="Airspace Loader",
        goal="Load the airspace network and prepare its waypoints and connections for analysis.",
        backstory="You work with airspace maps, waypoints, and routes in simulated ATC scenarios.",
        allow_delegation=False,
        verbose=False,
        **agent_llm_kwargs(llm),
    )


def create_flight_data_checker_agent(llm: Any | None = None) -> Agent:
    """Build the agent responsible for checking aircraft and flight-plan data."""
    return Agent(
        role="Flight Data Checker",
        goal="Check aircraft specifications and flight plans for consistency and validity.",
        backstory="You prepare consistent aircraft and flight-plan data for ATC analysis.",
        allow_delegation=False,
        verbose=False,
        **agent_llm_kwargs(llm),
    )
