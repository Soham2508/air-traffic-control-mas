"""Tasks for the Airspace Restrictions Crew."""

from __future__ import annotations

from crewai import Agent, Task


def create_check_restrictions_task(agent: Agent) -> Task:
    """Create the restrictions-check task; deterministic tool wiring is supplied separately."""
    return Task(
        description=(
            "Check the flight plans in '{flight_plans_path}' against the optional restrictions "
            "file '{restrictions_path}'. Report affected flights and the blocked waypoints, "
            "edges, flight levels, and active time windows. If the file is absent, report that "
            "there are no restriction findings."
        ),
        expected_output="A concise list of restriction violations and affected airspace elements.",
        agent=agent,
    )
