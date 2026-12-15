from pathlib import Path

import pytest

from atc_mas.main import ATCFlow, apply_recheck, merge_amended_plans, retain_validated
from atc_mas.models import (
    AnalysisStatus,
    Conflict,
    ConflictDetectionResult,
    FlightPlan,
    ManoeuvreKind,
    ResolutionProposal,
    ResolutionStatus,
)

DATA_INPUT = Path(__file__).resolve().parents[2] / "data" / "input"
CONFLICT = Conflict(
    aircraft_1="AC1",
    aircraft_2="AC2",
    time_s=112.5,
    horizontal_distance_nm=0.0,
    vertical_distance_ft=0.0,
    segment_1=["A", "B"],
    segment_2=["B", "A"],
)
PLANS = [
    FlightPlan(aircraft_id="AC1", route=["A", "B"], departure_time_s=0.0, cruise_altitude_ft=30000.0),
    FlightPlan(aircraft_id="AC2", route=["B", "A"], departure_time_s=0.0, cruise_altitude_ft=30000.0),
]
CLIMB = FlightPlan(aircraft_id="AC2", route=["B", "A"], departure_time_s=0.0, cruise_altitude_ft=32000.0)


def proposal(status, manoeuvre=ManoeuvreKind.FLIGHT_LEVEL_CHANGE, value=2000.0, plans=(CLIMB,)):
    return ResolutionProposal(
        conflict=CONFLICT,
        status=status,
        summary="climb AC2",
        manoeuvre=manoeuvre,
        value=value,
        modified_flight_plans=list(plans),
    )


def run_flow(tmp_path, flight_plans, aircraft="sample_aircraft.json"):
    flow = ATCFlow()
    flow.kickoff(
        inputs={
            "airspace_path": str(DATA_INPUT / "sample_airspace.graphml"),
            "aircraft_path": str(DATA_INPUT / aircraft),
            "flight_plans_path": str(DATA_INPUT / flight_plans),
            "case_base_path": str(tmp_path / "cases.json"),
            "amended_flight_plans_path": str(tmp_path / "amended.json"),
            "output_json_path": str(tmp_path / "result.json"),
            "output_report_path": str(tmp_path / "report.md"),
        }
    )
    return flow.state


def test_flow_conflict_retries_once_then_reports_not_cleared(tmp_path):
    state = run_flow(tmp_path, "sample_conflict_flight_plans.json")
    assert state.attempts == 2  # router C looped back to Tactical Resolution once
    assert state.recheck is not None and state.recheck.has_conflicts
    assert state.analysis.analysis_status is AnalysisStatus.CONFLICTS_UNRESOLVED
    assert set(state.retrieved_cases) == {"AC1-AC2@112.5"}
    assert (tmp_path / "report.md").is_file() and (tmp_path / "amended.json").is_file()
    assert not (tmp_path / "cases.json").exists()  # nothing validated, nothing retained


def test_flow_without_conflicts_skips_resolution(tmp_path):
    state = run_flow(tmp_path, "sample_no_conflict_flight_plans.json")
    assert state.attempts == 0 and state.recheck is None
    assert state.analysis.analysis_status is AnalysisStatus.NO_CONFLICTS_DETECTED
    assert (tmp_path / "report.md").is_file()


def test_flow_invalid_input_goes_straight_to_reporting(tmp_path):
    state = run_flow(tmp_path, "sample_conflict_flight_plans.json", aircraft="missing.json")
    assert state.attempts == 0
    assert state.analysis.analysis_status is AnalysisStatus.INVALID_INPUT
    assert (tmp_path / "report.md").is_file()


def test_merge_amended_plans_replaces_only_changed_flights():
    merged = merge_amended_plans(PLANS, [proposal(ResolutionStatus.PROPOSED)])
    assert merged == [PLANS[0], CLIMB]
    assert merge_amended_plans(PLANS, [proposal(ResolutionStatus.REJECTED)]) == PLANS


@pytest.mark.parametrize(
    ("recheck", "expected"),
    [
        (ConflictDetectionResult(), ResolutionStatus.VALIDATED),
        (ConflictDetectionResult(conflicts=[CONFLICT]), ResolutionStatus.REJECTED),
    ],
)
def test_apply_recheck_marks_proposed_only(recheck, expected):
    unresolved = proposal(ResolutionStatus.UNRESOLVED)
    result = apply_recheck([proposal(ResolutionStatus.PROPOSED), unresolved], recheck)
    assert [r.status for r in result] == [expected, ResolutionStatus.UNRESOLVED]


def test_retain_validated_stores_only_validated_manoeuvres(tmp_path):
    path = tmp_path / "cases.json"
    resolutions = [
        proposal(ResolutionStatus.VALIDATED),
        proposal(ResolutionStatus.REJECTED, value=1000.0),
        proposal(ResolutionStatus.VALIDATED, manoeuvre=None, value=None),
    ]
    stored = retain_validated(path, resolutions)
    assert [(c.manoeuvre, c.value) for c in stored] == [(ManoeuvreKind.FLIGHT_LEVEL_CHANGE, 2000.0)]
    assert retain_validated(path, resolutions) == []  # already known
