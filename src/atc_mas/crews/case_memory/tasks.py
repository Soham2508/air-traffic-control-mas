"""Tasks for the Case Memory Crew."""

from __future__ import annotations

from crewai import Agent, Task


def create_retrieve_cases_task(agent: Agent) -> Task:
    """Retrieve similar past cases for every detected conflict (before Tactical Resolution)."""
    return Task(
        description=(
            "Call the retrieve_cases tool with airspace_path='{airspace_path}', "
            "aircraft_path='{aircraft_path}', flight_plans_path='{flight_plans_path}' and "
            "case_base_path='{case_base_path}'. For each conflict, list the encounter type and "
            "the retrieved cases exactly as returned. If no case matches, say so."
        ),
        expected_output="Per conflict: encounter type and retrieved cases, or 'no similar case'.",
        agent=agent,
    )


def create_retain_cases_task(agent: Agent) -> Task:
    """Summarise the resolutions the flow stored in the case base (after a passed re-check)."""
    return Task(
        description=(
            "The flow stored these re-checked resolutions in '{case_base_path}': "
            "{retained_cases}. Summarise which encounter types and manoeuvres were added. "
            "Do not add, change or remove any case."
        ),
        expected_output="A short summary of the cases added to the case base in this run.",
        agent=agent,
    )
