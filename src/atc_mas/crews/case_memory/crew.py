"""Case Memory Crew assembly (one crew per phase: retrieve, retain)."""

from __future__ import annotations

from typing import Any

from crewai import Crew, Process

from atc_mas.crews.case_memory.agents import create_case_memory_analyst_agent
from atc_mas.crews.case_memory.tasks import create_retain_cases_task, create_retrieve_cases_task


def build_case_retrieval_crew(llm: Any | None = None) -> Crew:
    """Build (but do not run) the retrieve phase, run before Tactical Resolution."""
    analyst = create_case_memory_analyst_agent(llm)
    return Crew(
        agents=[analyst],
        tasks=[create_retrieve_cases_task(analyst)],
        process=Process.sequential,
        verbose=False,
    )


def build_case_retention_crew(llm: Any | None = None) -> Crew:
    """Build (but do not run) the retain phase, run after a passed re-check."""
    analyst = create_case_memory_analyst_agent(llm)
    return Crew(
        agents=[analyst],
        tasks=[create_retain_cases_task(analyst)],
        process=Process.sequential,
        verbose=False,
    )
