"""Tasks for the Tactical Resolution Crew (placeholder)."""

from __future__ import annotations

from crewai import Agent, Task


def create_propose_maneuvers_task(agent: Agent) -> Task:
    return Task(
        description="Review conflicts for scenario and record placeholder resolution proposals (NOT_IMPLEMENTED).",
        expected_output="List of unresolved conflict notices marked NOT_IMPLEMENTED.",
        agent=agent,
    )


def create_plan_alternate_route_task(agent: Agent, proposals_task: Task) -> Task:
    return Task(
        description=(
            "Using the tactical proposals, identify whether an alternate airspace route is "
            "needed and summarize a candidate route. This is a planning placeholder; do not "
            "claim that a conflict has been validated or resolved."
        ),
        expected_output="An alternate-route proposal or a statement that none is proposed.",
        agent=agent,
        context=[proposals_task],
    )
