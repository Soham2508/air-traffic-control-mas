"""Tactical Resolution Crew assembly (INCOMPLETE)."""

from __future__ import annotations

from typing import Any

from crewai import Crew, Process

from atc_mas.crews.tactical_resolution.agents import (
    create_flight_change_planner_agent,
    create_route_planner_agent,
)
from atc_mas.crews.tactical_resolution.tasks import (
    create_plan_alternate_route_task,
    create_propose_maneuvers_task,
)


def build_tactical_resolution_crew(llm: Any | None = None) -> Crew:
    """Build (but do not run) the Tactical Resolution Crew."""
    planner = create_flight_change_planner_agent(llm)
    route_planner = create_route_planner_agent(llm)
    propose = create_propose_maneuvers_task(planner)
    return Crew(
        agents=[planner, route_planner],
        tasks=[propose, create_plan_alternate_route_task(route_planner, propose)],
        process=Process.sequential,
        verbose=False,
    )
