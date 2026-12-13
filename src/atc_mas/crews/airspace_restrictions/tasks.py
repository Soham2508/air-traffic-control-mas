"""Tasks for the Airspace Restrictions Crew."""

from __future__ import annotations

from crewai import Agent, Task


def create_check_restrictions_task(agent: Agent) -> Task:
    """Create the restrictions-check task; requires ``restrictions_path`` in flow inputs."""
    return Task(
        description=(
            "Check the flight plans in '{flight_plans_path}' against the restrictions file "
            "'{restrictions_path}'. Report affected flights and the blocked waypoints, edges, "
            "flight levels, and active time windows."
        ),
        expected_output="A concise list of restriction violations and affected airspace elements.",
        agent=agent,
    )
