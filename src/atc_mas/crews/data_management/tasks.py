"""Tasks for Data Management Crew."""

from __future__ import annotations

from crewai import Agent, Task


def create_load_airspace_task(agent: Agent) -> Task:
    return Task(
        description="Load and summarize the airspace network from '{airspace_path}'.",
        expected_output="Summary of the loaded airspace network and any loading issues.",
        agent=agent,
    )


def create_check_flight_data_task(agent: Agent) -> Task:
    return Task(
        description=(
            "Check aircraft data in '{aircraft_path}' and flight plans in '{flight_plans_path}'. "
            "Report matching, timestamp-order, and data consistency issues."
        ),
        expected_output="Summary of aircraft and flight-plan validation.",
        agent=agent,
    )
