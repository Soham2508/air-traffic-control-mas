"""Surveillance & Conflict Crew assembly."""

from __future__ import annotations

from typing import Any

from crewai import Crew, Process

from atc_mas.crews.surveillance_conflict.agents import (
    create_aircraft_tracker_agent,
    create_conflict_detector_agent,
)
from atc_mas.crews.surveillance_conflict.tasks import (
    create_detect_conflicts_task,
    create_track_aircraft_task,
)


def build_surveillance_conflict_crew(llm: Any | None = None) -> Crew:
    """Build (but do not run) the Surveillance & Conflict Crew."""
    tracker = create_aircraft_tracker_agent(llm)
    detector = create_conflict_detector_agent(llm)
    return Crew(
        agents=[tracker, detector],
        tasks=[create_track_aircraft_task(tracker), create_detect_conflicts_task(detector)],
        process=Process.sequential,
        verbose=False,
    )
