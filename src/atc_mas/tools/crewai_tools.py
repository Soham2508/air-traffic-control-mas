"""CrewAI BaseTool wrappers around the deterministic tools."""

from __future__ import annotations

import json

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from atc_mas.pipeline import run_analysis
from atc_mas.tools.case_memory import classify_encounter, read_case_base, retrieve_cases


class ScenarioPathsInput(BaseModel):
    airspace_path: str = Field(..., description="Path to airspace GraphML file")
    aircraft_path: str = Field(..., description="Path to aircraft JSON file")
    flight_plans_path: str = Field(..., description="Path to flight plans JSON file")


class CaseMemoryInput(ScenarioPathsInput):
    case_base_path: str = Field(..., description="Path to the case base JSON file (may not exist yet)")


class ConflictDetectionTool(BaseTool):
    name: str = "detect_conflicts"
    description: str = "Run deterministic conflict detection on airspace, aircraft, and flight plans."
    args_schema: type[BaseModel] = ScenarioPathsInput

    def _run(self, airspace_path: str, aircraft_path: str, flight_plans_path: str) -> str:
        return run_analysis(airspace_path, aircraft_path, flight_plans_path).model_dump_json(indent=2)


class CaseMemoryTool(BaseTool):
    name: str = "retrieve_cases"
    description: str = (
        "Detect the conflicts in the scenario and, for each one, return the most similar "
        "past resolutions from the case base. Retrieved cases are hints, not validated fixes."
    )
    args_schema: type[BaseModel] = CaseMemoryInput

    def _run(self, airspace_path: str, aircraft_path: str, flight_plans_path: str, case_base_path: str) -> str:
        detection = run_analysis(airspace_path, aircraft_path, flight_plans_path).detection
        cases, issue = read_case_base(case_base_path)
        result = [
            {
                "aircraft_1": conflict.aircraft_1,
                "aircraft_2": conflict.aircraft_2,
                "time_s": conflict.time_s,
                "encounter": classify_encounter(conflict).value,
                "cases": [case.model_dump(mode="json") for case in retrieve_cases(conflict, cases)],
            }
            for conflict in detection.conflicts
        ]
        return json.dumps({"case_base_issue": issue, "conflicts": result}, indent=2)
