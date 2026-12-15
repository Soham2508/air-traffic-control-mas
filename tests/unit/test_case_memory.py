import json
from pathlib import Path

import pytest

from atc_mas.io.loaders import InputValidationError, load_cases
from atc_mas.models import Case, Conflict, Encounter, ManoeuvreKind
from atc_mas.tools.case_memory import (
    classify_encounter,
    read_case_base,
    retain_case,
    retrieve_cases,
)
from atc_mas.tools.crewai_tools import CaseMemoryTool

SAMPLE_CASES = Path(__file__).resolve().parents[2] / "data" / "input" / "sample_cases.json"


def conflict(segment_1, segment_2, vertical_ft=0.0):
    return Conflict(
        aircraft_1="AC1",
        aircraft_2="AC2",
        time_s=0.0,
        horizontal_distance_nm=0.0,
        vertical_distance_ft=vertical_ft,
        segment_1=segment_1,
        segment_2=segment_2,
    )


HEAD_ON = conflict(["A", "B"], ["B", "A"])


def case(case_id, encounter, vertical_ft, manoeuvre, value):
    return Case(
        case_id=case_id,
        encounter=encounter,
        vertical_distance_ft=vertical_ft,
        manoeuvre=manoeuvre,
        value=value,
    )


@pytest.mark.parametrize(
    ("segments", "expected"),
    [
        ((["A", "B"], ["B", "A"]), Encounter.HEAD_ON),
        ((["A", "B"], ["A", "B"]), Encounter.SAME_TRACK),
        ((["A", "B"], ["C", "B"]), Encounter.CROSSING),
    ],
)
def test_classify_encounter(segments, expected):
    assert classify_encounter(conflict(*segments)) == expected


def test_load_cases_missing_or_none_is_empty(tmp_path):
    assert load_cases(None) == []
    assert load_cases(tmp_path / "absent.json") == []


def test_load_cases_empty_list_is_empty(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text("[]", encoding="utf-8")
    assert load_cases(path) == []


def test_load_cases_rejects_bad_record(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps([{"case_id": "C1", "encounter": "SIDEWAYS"}]), encoding="utf-8")
    with pytest.raises(InputValidationError):
        load_cases(path)


def test_sample_case_base_loads():
    cases = load_cases(SAMPLE_CASES)
    assert {c.encounter for c in cases} == set(Encounter)


def test_retrieve_matches_encounter_and_ranks_by_similarity():
    cases = [
        case("C1", Encounter.HEAD_ON, 500.0, ManoeuvreKind.FLIGHT_LEVEL_CHANGE, 2000.0),
        case("C2", Encounter.CROSSING, 0.0, ManoeuvreKind.DEPARTURE_DELAY, 60.0),
        case("C3", Encounter.HEAD_ON, 0.0, ManoeuvreKind.DEPARTURE_DELAY, 300.0),
        case("C4", Encounter.HEAD_ON, 0.0, ManoeuvreKind.FLIGHT_LEVEL_CHANGE, 2000.0),
    ]
    assert [c.case_id for c in retrieve_cases(HEAD_ON, cases)] == ["C4", "C3", "C1"]
    assert [c.case_id for c in retrieve_cases(HEAD_ON, cases, k=1)] == ["C4"]


def test_retrieve_without_match_is_empty():
    assert retrieve_cases(HEAD_ON, []) == []


def test_retain_creates_file_and_skips_duplicates(tmp_path):
    path = tmp_path / "out" / "cases.json"
    first = retain_case(path, HEAD_ON, ManoeuvreKind.FLIGHT_LEVEL_CHANGE, 2000.0)
    assert first is not None and first.case_id == "C001"
    assert retain_case(path, HEAD_ON, ManoeuvreKind.FLIGHT_LEVEL_CHANGE, 2000.0) is None
    second = retain_case(path, HEAD_ON, ManoeuvreKind.DEPARTURE_DELAY, 120.0)
    assert second is not None and second.case_id == "C002"
    assert load_cases(path) == [first, second]
    assert [p.name for p in path.parent.iterdir()] == ["cases.json"]  # no temp file left


def test_read_case_base_ignores_a_broken_file(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text('[{"case_id": "C1"}]', encoding="utf-8")
    cases, issue = read_case_base(path)
    assert cases == [] and "ignored" in issue
    assert read_case_base(tmp_path / "missing.json") == ([], None)


def test_case_memory_tool_reports_a_broken_case_base(tmp_path):
    data = Path(__file__).resolve().parents[2] / "data" / "input"
    bad = tmp_path / "cases.json"
    bad.write_text("not json", encoding="utf-8")
    out = json.loads(
        CaseMemoryTool()._run(
            str(data / "sample_airspace.graphml"),
            str(data / "sample_aircraft.json"),
            str(data / "sample_conflict_flight_plans.json"),
            str(bad),
        )
    )
    assert out["case_base_issue"] and len(out["conflicts"]) == 1
