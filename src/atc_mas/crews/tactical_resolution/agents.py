"""Agents for the Tactical Resolution Crew (placeholder scaffold)."""

from __future__ import annotations

from typing import Any

from crewai import Agent

from atc_mas.crews.common import agent_llm_kwargs


def create_flight_change_planner_agent(llm: Any | None = None) -> Agent:
    return Agent(
        role="Flight Change Planner",
        goal="Propose flight-level, speed, or departure-time changes for detected conflicts.",
        backstory="Plans potential resolution maneuvers. Tactical resolution is not implemented in this scaffold.",
        allow_delegation=False,
        verbose=False,
        **agent_llm_kwargs(llm),
    )


def create_route_planner_agent(llm: Any | None = None) -> Agent:
    return Agent(
        role="Route Planner",
        goal="Propose an alternative route when speed or flight-level changes are insufficient.",
        backstory="You find usable alternate waypoint sequences through the airspace network.",
        allow_delegation=False,
        verbose=False,
        **agent_llm_kwargs(llm),
    )
