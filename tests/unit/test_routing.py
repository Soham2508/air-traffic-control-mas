import pytest

from atc_mas.flows.routing import (
    MAX_RESOLUTION_ATTEMPTS,
    Route,
    route_detection,
    route_inputs,
    route_recheck,
)
from atc_mas.models import Conflict, ConflictDetectionResult, IssueCode, ValidationIssue

ISSUE = ValidationIssue(code=IssueCode.EMPTY_INPUT, message="empty", source="aircraft.json")
CONFLICT = Conflict(
    aircraft_1="A",
    aircraft_2="B",
    time_s=0.0,
    horizontal_distance_nm=1.0,
    vertical_distance_ft=0.0,
    segment_1=["X", "Y"],
    segment_2=["Y", "X"],
)
CLEAR = ConflictDetectionResult()
CONFLICTING = ConflictDetectionResult(conflicts=[CONFLICT])
INVALID = ConflictDetectionResult(validation_issues=[ISSUE])


def test_route_inputs():
    assert route_inputs([ISSUE]) == Route.INVALID_INPUT
    assert route_inputs([]) == Route.INPUT_VALID


def test_route_detection():
    assert route_detection(CLEAR) == Route.NO_RESOLUTION_NEEDED
    assert route_detection(CONFLICTING) == Route.RESOLUTION_NEEDED


@pytest.mark.parametrize(
    ("detection", "attempts", "expected"),
    [
        (CLEAR, 1, Route.ALL_RESOLVED),
        (CLEAR, MAX_RESOLUTION_ATTEMPTS, Route.ALL_RESOLVED),
        (CONFLICTING, 1, Route.RETRY_RESOLUTION),
        (CONFLICTING, MAX_RESOLUTION_ATTEMPTS, Route.NOT_CLEARED),
        (INVALID, 1, Route.RETRY_RESOLUTION),
        (INVALID, MAX_RESOLUTION_ATTEMPTS, Route.NOT_CLEARED),
    ],
)
def test_route_recheck(detection, attempts, expected):
    assert route_recheck(detection, attempts=attempts) == expected
