"""ATC-MAS flow: the CrewAI Flow that coordinates the five crews.

Routers (pure logic in :mod:`atc_mas.flows.routing`):

- **A, inputs valid?** invalid input goes straight to Reporting.
- **B, conflicts found?** conflicts go to Case Memory (retrieve), then Tactical Resolution.
- **C, re-check clean?** after Surveillance & Conflict re-checks the amended plans:
  clean -> Case Memory (retain) -> Reporting; conflicts remain -> retry Tactical
  Resolution (at most ``MAX_RESOLUTION_ATTEMPTS`` attempts); limit reached -> Reporting.

Every routing decision uses deterministic tool output stored in the flow state, never
LLM text. With ``run_crews=False`` (the default) the flow runs the deterministic tools only,
so it needs no LLM key; with ``run_crews=True`` each step also kicks off its crew.

Run: ``uv run kickoff`` (``ATC_MAS_RUN_CREWS=1`` also runs the LLM crews) · Plot: ``crewai flow plot`` (writes ``docs/task2/flow_plot/atc_flow.html``).
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any, Literal

from crewai.flow.flow import Flow, listen, or_, router, start
from pydantic import BaseModel, Field

from atc_mas.config import SeparationMinima
from atc_mas.crews.case_memory import build_case_retention_crew, build_case_retrieval_crew
from atc_mas.crews.data_management import build_data_management_crew
from atc_mas.crews.reporting import build_reporting_crew
from atc_mas.crews.surveillance_conflict import build_surveillance_conflict_crew
from atc_mas.crews.tactical_resolution import build_tactical_resolution_crew
from atc_mas.flows.routing import route_detection, route_inputs, route_recheck
from atc_mas.io.loaders import InputValidationError, load_flight_plans
from atc_mas.models import (
    ATCAnalysis,
    Case,
    ConflictDetectionResult,
    FlightPlan,
    ResolutionProposal,
    ResolutionStatus,
)
from atc_mas.pipeline import run_analysis, write_outputs
from atc_mas.tools.case_memory import read_case_base, retain_case, retrieve_cases
from atc_mas.tools.maneuver_planning import propose_resolutions

SAMPLE_INPUTS = {
    "airspace_path": "data/input/sample_airspace.graphml",
    "aircraft_path": "data/input/sample_aircraft.json",
    "flight_plans_path": "data/input/sample_conflict_flight_plans.json",
}


class ATCState(BaseModel):
    """Flow state: inputs, deterministic results and the retry counter."""

    airspace_path: str = ""
    aircraft_path: str = ""
    flight_plans_path: str = ""
    case_base_path: str = "data/output/cases.json"  # read before planning, extended after a clean re-check
    amended_flight_plans_path: str = "data/output/amended_flight_plans.json"
    output_json_path: str = "data/output/conflict_result.json"
    output_report_path: str = "data/output/atc_report.md"
    separation_minima: SeparationMinima = Field(default_factory=SeparationMinima)
    run_crews: bool = False

    analysis: ATCAnalysis | None = None
    recheck: ConflictDetectionResult | None = None
    retrieved_cases: dict[str, list[Case]] = Field(default_factory=dict)
    retained_cases: list[Case] = Field(default_factory=list)
    retry_feedback: dict[str, Any] = Field(default_factory=dict)  # why the previous attempt failed
    case_memory_issues: list[str] = Field(default_factory=list)  # broken case base: ignored, run continues
    attempts: int = 0
    crew_outputs: dict[str, str] = Field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Deterministic helpers (tested without CrewAI kickoff)
# --------------------------------------------------------------------------- #
def merge_amended_plans(plans: list[FlightPlan], resolutions: list[ResolutionProposal]) -> list[FlightPlan]:
    """Replace each flight plan changed by a proposed or validated resolution."""
    changed = {
        plan.aircraft_id: plan
        for r in resolutions
        if r.status in (ResolutionStatus.PROPOSED, ResolutionStatus.VALIDATED)
        for plan in r.modified_flight_plans
    }
    return [changed.get(plan.aircraft_id, plan) for plan in plans]


def apply_recheck(resolutions: list[ResolutionProposal], recheck: ConflictDetectionResult) -> list[ResolutionProposal]:
    """Mark PROPOSED manoeuvres VALIDATED after a clean re-check, REJECTED otherwise."""
    clean = recheck.is_valid and not recheck.has_conflicts
    status = ResolutionStatus.VALIDATED if clean else ResolutionStatus.REJECTED
    return [
        r.model_copy(update={"status": status}) if r.status is ResolutionStatus.PROPOSED else r
        for r in resolutions
    ]


def retry_feedback(recheck: ConflictDetectionResult, resolutions: list[ResolutionProposal]) -> dict[str, Any]:
    """What the re-check found wrong with the previous attempt, for the next one."""
    return {
        "remaining_conflicts": [c.model_dump(mode="json") for c in recheck.conflicts],
        "validation_issues": [i.model_dump(mode="json") for i in recheck.validation_issues],
        "rejected_resolutions": [
            r.model_dump(mode="json", include={"conflict", "summary", "manoeuvre", "value", "validation_notes"})
            for r in resolutions
            if r.status is ResolutionStatus.REJECTED
        ],
    }


def retain_validated(path: str | Path, resolutions: list[ResolutionProposal]) -> list[Case]:
    """Store every VALIDATED resolution with a known manoeuvre; return the new cases."""
    new_cases = []
    for r in resolutions:
        if r.status is ResolutionStatus.VALIDATED and r.manoeuvre is not None and r.value is not None:
            case = retain_case(path, r.conflict, r.manoeuvre, r.value)
            if case is not None:
                new_cases.append(case)
    return new_cases


# --------------------------------------------------------------------------- #
# Flow
# --------------------------------------------------------------------------- #
class ATCFlow(Flow[ATCState]):
    """Coordinates Data Management, Surveillance & Conflict, Case Memory, Tactical Resolution, Reporting."""

    def _crew_inputs(self) -> dict[str, Any]:
        s = self.state
        return {
            "airspace_path": s.airspace_path,
            "aircraft_path": s.aircraft_path,
            "flight_plans_path": s.flight_plans_path,
            "case_base_path": s.case_base_path,
            "retained_cases": json.dumps([c.model_dump(mode="json") for c in s.retained_cases]),
            "retrieved_cases": json.dumps(
                {k: [c.model_dump(mode="json") for c in v] for k, v in s.retrieved_cases.items()}
            ),
            "retry_feedback": json.dumps(s.retry_feedback),
            "analysis_json": s.analysis.model_dump_json() if s.analysis else "{}",
        }

    def _run_crew(self, name: str, build: Any, **overrides: str) -> None:
        if self.state.run_crews:
            result = build().kickoff(inputs={**self._crew_inputs(), **overrides})
            self.state.crew_outputs[name] = str(result)

    @start()
    def data_management(self) -> None:
        """Crew 1: load and validate the inputs; detect conflicts with T4."""
        s = self.state
        s.analysis = run_analysis(s.airspace_path, s.aircraft_path, s.flight_plans_path, s.separation_minima)
        self._run_crew("data_management", build_data_management_crew)

    @router(data_management)
    def router_a(self) -> Literal["input_valid", "invalid_input"]:
        """Router A: any validation issue sends the run straight to Reporting."""
        return route_inputs(self.state.analysis.detection.validation_issues).value

    @listen("input_valid")
    def surveillance_conflict(self) -> None:
        """Crew 2: explain the conflicts that T4 detected."""
        self._run_crew("surveillance_conflict", build_surveillance_conflict_crew)

    @router(surveillance_conflict)
    def router_b(self) -> Literal["resolution_needed", "no_resolution_needed"]:
        """Router B: detected conflicts need resolution."""
        return route_detection(self.state.analysis.detection).value

    @listen("resolution_needed")
    def case_retrieval(self) -> None:
        """Crew 3 (retrieve): past resolutions of similar conflicts, as hints for planning."""
        cases, issue = read_case_base(self.state.case_base_path)
        if issue:
            self.state.case_memory_issues.append(issue)
        self.state.retrieved_cases = {
            f"{c.aircraft_1}-{c.aircraft_2}@{c.time_s}": retrieve_cases(c, cases)
            for c in self.state.analysis.detection.conflicts
        }
        self._run_crew("case_retrieval", build_case_retrieval_crew)

    @listen(or_(case_retrieval, "retry_resolution"))
    def tactical_resolution(self) -> None:
        """Crew 4: one planning attempt with T5 (and T6 for reroutes); writes the amended plans."""
        s = self.state
        s.attempts += 1
        if s.recheck is not None:  # a retry: pass on why the previous attempt failed
            s.retry_feedback = retry_feedback(s.recheck, s.analysis.resolutions)
        s.analysis.resolutions = propose_resolutions(s.analysis.detection.conflicts)
        plans = merge_amended_plans(load_flight_plans(s.flight_plans_path), s.analysis.resolutions)
        path = Path(s.amended_flight_plans_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps([p.model_dump(mode="json") for p in plans], indent=2) + "\n", encoding="utf-8")
        self._run_crew("tactical_resolution", build_tactical_resolution_crew)

    @listen(tactical_resolution)
    def recheck_conflicts(self) -> None:
        """Crew 2 again: re-run T4 on the full set of amended plans."""
        s = self.state
        s.recheck = run_analysis(
            s.airspace_path, s.aircraft_path, s.amended_flight_plans_path, s.separation_minima
        ).detection
        s.analysis.resolutions = apply_recheck(s.analysis.resolutions, s.recheck)
        self._run_crew("recheck_conflicts", build_surveillance_conflict_crew, flight_plans_path=s.amended_flight_plans_path)

    @router(recheck_conflicts)
    def router_c(self) -> Literal["all_resolved", "retry_resolution", "not_cleared"]:
        """Router C: clean re-check is resolved; otherwise retry until the attempt limit."""
        return route_recheck(self.state.recheck, attempts=self.state.attempts).value

    @listen("all_resolved")
    def case_retention(self) -> None:
        """Crew 3 (retain): T7 stores the validated resolutions; the analyst reports them."""
        try:
            self.state.retained_cases = retain_validated(self.state.case_base_path, self.state.analysis.resolutions)
        except InputValidationError as exc:  # never overwrite a broken case base; still report
            self.state.case_memory_issues.append(f"Case base {self.state.case_base_path} not updated: {exc}")
        self._run_crew("case_retention", build_case_retention_crew)

    @listen(or_("invalid_input", "no_resolution_needed", "not_cleared", case_retention))
    def reporting(self) -> ATCAnalysis:
        """Crew 5: write the JSON result and the Markdown report (T8)."""
        s = self.state
        write_outputs(s.analysis, s.output_json_path, s.output_report_path)
        self._run_crew("reporting", build_reporting_crew)
        return s.analysis


def kickoff() -> None:
    """Run the flow on the sample conflict scenario.

    Deterministic tools only by default (no LLM key needed); ``ATC_MAS_RUN_CREWS=1`` also
    kicks off each crew and prints its answer.
    """
    flow = ATCFlow()
    run_crews = os.getenv("ATC_MAS_RUN_CREWS", "").strip().lower() in {"1", "true", "yes"}
    flow.kickoff(inputs={**SAMPLE_INPUTS, "run_crews": run_crews})
    print(f"Analysis status: {flow.state.analysis.analysis_status.value} (attempts: {flow.state.attempts})")
    for issue in flow.state.case_memory_issues:
        print(f"Warning: {issue}")
    for name, output in flow.state.crew_outputs.items():
        print(f"\n=== {name} ===\n{output}")
    print(f"Report: {flow.state.output_report_path}")


def plot() -> None:
    """Write the flow diagram (HTML + its JS and CSS) to ``docs/task2/flow_plot/``."""
    html = Path(ATCFlow().plot("atc_flow.html", show=False))  # CrewAI writes to a temp folder
    target = Path("docs/task2/flow_plot")
    shutil.copytree(html.parent, target, dirs_exist_ok=True)
    print(f"Flow plot: {target / html.name}")


if __name__ == "__main__":
    kickoff()
