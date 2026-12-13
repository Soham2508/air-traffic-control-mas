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
    CONFLICTS_DETECTED = "conflicts_detected"
    NO_CONFLICTS = "no_conflicts"
    ALL_RESOLVED = "all_resolved"
    RETRY_RESOLUTION = "retry_resolution"
    NOT_CLEARED = "not_cleared"


def route_inputs(validation_issues: Sequence[ValidationIssue]) -> Route:
    """Router A: any validation issue sends the run straight to Reporting."""
    return Route.INVALID_INPUT if validation_issues else Route.INPUT_VALID


def route_restrictions(restrictions_path: str | None) -> Route:
    """Router R: run Airspace Restrictions only when a restrictions file is given."""
    return Route.CHECK_RESTRICTIONS if restrictions_path else Route.NO_RESTRICTIONS


def route_detection(detection: ConflictDetectionResult, violation_count: int) -> Route:
    """Router B: conflicts or restriction violations go to Tactical Resolution."""
    if detection.has_conflicts or violation_count:
        return Route.CONFLICTS_DETECTED
    return Route.NO_CONFLICTS


def route_recheck(detection: ConflictDetectionResult, violation_count: int, attempts: int) -> Route:
    """Router C: decide after re-detection on the amended plans.

    A re-check with validation issues never counts as resolved. ``attempts`` is the
    number of Tactical Resolution runs so far.
    """
    if detection.is_valid and not detection.has_conflicts and not violation_count:
        return Route.ALL_RESOLVED
    if attempts < MAX_RESOLUTION_ATTEMPTS:
        return Route.RETRY_RESOLUTION
    return Route.NOT_CLEARED
