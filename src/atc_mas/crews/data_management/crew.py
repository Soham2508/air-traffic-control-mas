"""Data Management Crew assembly."""

from __future__ import annotations

from typing import Any

from crewai import Crew, Process

from atc_mas.crews.data_management.agents import (
    create_airspace_loader_agent,
    create_flight_data_checker_agent,
)
from atc_mas.crews.data_management.tasks import (
    create_check_flight_data_task,
    create_load_airspace_task,
)


def build_data_management_crew(llm: Any | None = None) -> Crew:
    """Build (but do not run) the Data Management Crew."""
    loader = create_airspace_loader_agent(llm)
    checker = create_flight_data_checker_agent(llm)
    return Crew(
        agents=[loader, checker],
        tasks=[create_load_airspace_task(loader), create_check_flight_data_task(checker)],
        process=Process.sequential,
        verbose=False,
    )
