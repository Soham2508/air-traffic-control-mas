"""Pure routing decisions used by the ATC Flow routers (no CrewAI import)."""

from __future__ import annotations

from collections.abc import Sequence
from enum import Enum

from atc_mas.models import ConflictDetectionResult, ValidationIssue

MAX_RESOLUTION_ATTEMPTS = 2


class Route(str, Enum):
    """Router outcomes. Values are the CrewAI Flow event names."""

    INVALID_INPUT = "invalid_input"
    INPUT_VALID = "input_valid"
    CHECK_RESTRICTIONS = "check_restrictions"
    NO_RESTRICTIONS = "no_restrictions"
    RESOLUTION_NEEDED = "resolution_needed"
    NO_RESOLUTION_NEEDED = "no_resolution_needed"
    ALL_RESOLVED = "all_resolved"
    RETRY_RESOLUTION = "retry_resolution"
    NOT_CLEARED = "not_cleared"


def route_inputs(validation_issues: Sequence[ValidationIssue]) -> Route:
    """Router A: any validation issue sends the run straight to Reporting."""
    return Route.INVALID_INPUT if validation_issues else Route.INPUT_VALID


# placeholder: router R assumes option A1 (Airspace Restrictions); revisit after the team's crew decision
def route_restrictions(restrictions_path: str | None) -> Route:
    """Router R: run Airspace Restrictions only when a restrictions file is given."""
    return Route.CHECK_RESTRICTIONS if restrictions_path else Route.NO_RESTRICTIONS


def route_detection(detection: ConflictDetectionResult, violation_count: int = 0) -> Route:
    """Router B: conflicts or restriction violations go to Tactical Resolution."""
    if detection.has_conflicts or violation_count:
        return Route.RESOLUTION_NEEDED
    return Route.NO_RESOLUTION_NEEDED


def route_recheck(
    detection: ConflictDetectionResult, attempts: int, violation_count: int = 0
) -> Route:
    """Router C: a valid, clean re-check is resolved; otherwise retry until the attempt limit."""
    if detection.is_valid and not detection.has_conflicts and not violation_count:
        return Route.ALL_RESOLVED
    if attempts < MAX_RESOLUTION_ATTEMPTS:
        return Route.RETRY_RESOLUTION
    return Route.NOT_CLEARED
