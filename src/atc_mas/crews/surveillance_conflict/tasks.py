"""Tasks for the Surveillance & Conflict Crew.

Inputs interpolated at ``kickoff``: ``airspace_path``, ``aircraft_path``,
``flight_plans_path``.
"""

from __future__ import annotations

from crewai import Agent, Task


def create_assess_conflicts_task(agent: Agent) -> Task:
    # NOTE: the Flow routes on the deterministic ConflictDetectionResult, never on this text.
    return Task(
        description=(
            "Call the detect_conflicts tool with airspace_path='{airspace_path}', "
            "aircraft_path='{aircraft_path}' and flight_plans_path='{flight_plans_path}'. "
            "If 'is_valid' is false, say the analysis is incomplete and list the issues. "
            "Otherwise report the conflict count and, for each conflict, the aircraft pair, "
            "time, horizontal and vertical separation, and segments, exactly as returned."
        ),
        expected_output="A short, factual Markdown summary of the tool's ConflictDetectionResult.",
        agent=agent,
    )


def create_recheck_amended_plans_task(agent: Agent) -> Task:
    """Re-run conflict detection after a proposed flight-plan amendment.

    This is a Task 2 skeleton. The coordinating Flow must provide
    ``amended_flight_plans_path`` when kicking off this task and must base
    routing/approval on the deterministic detection result, not LLM prose.
    """
    return Task(
        description=(
            "Re-check proposed amended flight plans using the same deterministic "
            "detect_conflicts tool. Pass airspace_path='{airspace_path}', "
            "aircraft_path='{aircraft_path}' and "
            "flight_plans_path='{amended_flight_plans_path}'. "
            "If the input is invalid, report validation issues. Otherwise, report "
            "all remaining or newly introduced separation conflicts with exact "
            "aircraft pairs, times and separations returned by the tool. "
            "Do not assert that a manoeuvre is safe based only on your narrative; "
            "the Flow must decide from the structured deterministic result."
        ),
        expected_output=(
            "A factual Markdown summary of the amended-plan detection result, "
            "including any remaining/new conflicts and validation issues."
        ),
        agent=agent,
    )
