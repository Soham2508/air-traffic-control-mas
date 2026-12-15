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
    RESOLUTION_NEEDED = "resolution_needed"
    NO_RESOLUTION_NEEDED = "no_resolution_needed"
    ALL_RESOLVED = "all_resolved"
    RETRY_RESOLUTION = "retry_resolution"
    NOT_CLEARED = "not_cleared"


def route_inputs(validation_issues: Sequence[ValidationIssue]) -> Route:
    """Router A: any validation issue sends the run straight to Reporting."""
    return Route.INVALID_INPUT if validation_issues else Route.INPUT_VALID


def route_detection(detection: ConflictDetectionResult) -> Route:
    """Router B: detected conflicts go to Case Memory and Tactical Resolution."""
    if detection.has_conflicts:
        return Route.RESOLUTION_NEEDED
    return Route.NO_RESOLUTION_NEEDED


def route_recheck(detection: ConflictDetectionResult, attempts: int) -> Route:
    """Router C: a valid, clean re-check is resolved; otherwise retry until the attempt limit."""
    if detection.is_valid and not detection.has_conflicts:
        return Route.ALL_RESOLVED
    if attempts < MAX_RESOLUTION_ATTEMPTS:
        return Route.RETRY_RESOLUTION
    return Route.NOT_CLEARED
