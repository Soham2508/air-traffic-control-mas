from pathlib import Path

import pytest

from atc_mas.flows.routing import (
    MAX_RESOLUTION_ATTEMPTS,
    Route,
    route_detection,
    route_inputs,
    route_recheck,
    route_restrictions,
)
from atc_mas.io.loaders import load_scenario
from atc_mas.models import Conflict, ConflictDetectionResult, IssueCode, ValidationIssue
from atc_mas.tools.conflict_detection import detect_conflicts

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_INPUT = REPO_ROOT / "data" / "input"


def test_conflict_detection_one_conflict():
    scenario = load_scenario(
        DATA_INPUT / "sample_airspace.graphml",
        DATA_INPUT / "sample_aircraft.json",
        DATA_INPUT / "sample_conflict_flight_plans.json",
    )
    res = detect_conflicts(scenario.aircraft, scenario.flight_plans, scenario.graph)
    assert res.is_valid
    assert res.has_conflicts
    assert res.conflict_count == 1
    assert route_detection(res, violation_count=0) == Route.CONFLICTS_DETECTED


def test_conflict_detection_no_conflict():
    scenario = load_scenario(
        DATA_INPUT / "sample_airspace.graphml",
        DATA_INPUT / "sample_aircraft.json",
        DATA_INPUT / "sample_no_conflict_flight_plans.json",
    )
    res = detect_conflicts(scenario.aircraft, scenario.flight_plans, scenario.graph)
    assert res.is_valid
    assert not res.has_conflicts
    assert res.conflict_count == 0
    assert route_detection(res, violation_count=0) == Route.NO_CONFLICTS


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


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("data/input/restrictions.json", Route.CHECK_RESTRICTIONS),
        (None, Route.NO_RESTRICTIONS),
        ("", Route.NO_RESTRICTIONS),
    ],
)
def test_route_restrictions(path, expected):
    assert route_restrictions(path) == expected


@pytest.mark.parametrize(
    ("detection", "violations", "expected"),
    [
        (CLEAR, 0, Route.NO_CONFLICTS),
        (CONFLICTING, 0, Route.CONFLICTS_DETECTED),
        (CLEAR, 1, Route.CONFLICTS_DETECTED),
    ],
)
def test_route_detection(detection, violations, expected):
    assert route_detection(detection, violations) == expected


@pytest.mark.parametrize(
    ("detection", "violations", "attempts", "expected"),
    [
        (CLEAR, 0, 1, Route.ALL_RESOLVED),
        (CONFLICTING, 0, 1, Route.RETRY_RESOLUTION),
        (CLEAR, 1, 1, Route.RETRY_RESOLUTION),
        (CONFLICTING, 0, MAX_RESOLUTION_ATTEMPTS, Route.NOT_CLEARED),
        (INVALID, 0, 1, Route.RETRY_RESOLUTION),
        (INVALID, 0, MAX_RESOLUTION_ATTEMPTS, Route.NOT_CLEARED),
    ],
)
def test_route_recheck(detection, violations, attempts, expected):
    assert route_recheck(detection, violations, attempts) == expected
