import pytest

from atc_mas.flows.routing import MAX_RESOLUTION_ATTEMPTS, Route, route_detection, route_recheck
from atc_mas.models import ConflictDetectionResult, IssueCode, ValidationIssue

CLEAR = ConflictDetectionResult()
INVALID = ConflictDetectionResult(
    validation_issues=[
        ValidationIssue(code=IssueCode.EMPTY_INPUT, message="empty", source="aircraft.json")
    ]
)


def test_violations_alone_need_resolution():
    assert route_detection(CLEAR, violation_count=1) == Route.RESOLUTION_NEEDED


@pytest.mark.parametrize(
    ("detection", "violations", "attempts", "expected"),
    [
        (CLEAR, 0, 1, Route.ALL_RESOLVED),
        (CLEAR, 1, 1, Route.RETRY_RESOLUTION),
        (CLEAR, 1, MAX_RESOLUTION_ATTEMPTS, Route.NOT_CLEARED),
        (INVALID, 0, 1, Route.RETRY_RESOLUTION),
    ],
)
def test_route_recheck(detection, violations, attempts, expected):
    assert route_recheck(detection, attempts, violations) == expected
