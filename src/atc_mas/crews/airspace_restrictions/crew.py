"""Airspace Restrictions Crew assembly."""

from __future__ import annotations

from typing import Any

from crewai import Crew, Process

from atc_mas.crews.airspace_restrictions.agents import create_restrictions_analyst_agent
from atc_mas.crews.airspace_restrictions.tasks import create_check_restrictions_task


def build_airspace_restrictions_crew(llm: Any | None = None) -> Crew:
    """Build (but do not run) the Airspace Restrictions Crew."""
    analyst = create_restrictions_analyst_agent(llm)
    return Crew(
        agents=[analyst],
        tasks=[create_check_restrictions_task(analyst)],
        process=Process.sequential,
        verbose=False,
    )
