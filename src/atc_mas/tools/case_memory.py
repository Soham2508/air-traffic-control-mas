"""Case memory (T7): retrieve past resolutions for similar conflicts, retain new ones.

Case-based reasoning across runs: *retrieve* the cases that solved a similar
encounter before, and *retain* every resolution whose re-check passed. A
retrieved case is only a hint for Tactical Resolution; the manoeuvre must still
pass the same filtering and full-traffic re-check as any other candidate.

Everything here is deterministic: the same case base and conflict always give
the same ranking.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from atc_mas.io.loaders import InputValidationError, PathLike, load_cases
from atc_mas.models import Case, Conflict, Encounter, ManoeuvreKind

_KIND_ORDER = list(ManoeuvreKind)


def read_case_base(path: PathLike | None) -> tuple[list[Case], str | None]:
    """Load the case base; a broken file gives an empty base plus the reason.

    The case base is optional, so a bad file must not stop the run.
    """
    try:
        return load_cases(path), None
    except InputValidationError as exc:
        return [], f"Case base {path} ignored: {exc}"


def classify_encounter(conflict: Conflict) -> Encounter:
    """Same segment is same-track, reversed segment is head-on, anything else is crossing."""
    if conflict.segment_1 == conflict.segment_2:
        return Encounter.SAME_TRACK
    if conflict.segment_1 == conflict.segment_2[::-1]:
        return Encounter.HEAD_ON
    return Encounter.CROSSING


def retrieve_cases(conflict: Conflict, cases: list[Case], k: int = 3) -> list[Case]:
    """Return up to ``k`` cases with the same encounter, most similar first.

    Ranking: closest vertical distance, then manoeuvre preference order, then
    smallest manoeuvre, then case id.
    """
    encounter = classify_encounter(conflict)
    matches = [case for case in cases if case.encounter is encounter]
    matches.sort(
        key=lambda case: (
            abs(case.vertical_distance_ft - conflict.vertical_distance_ft),
            _KIND_ORDER.index(case.manoeuvre),
            abs(case.value),
            case.case_id,
        )
    )
    return matches[:k]


def retain_case(path: PathLike, conflict: Conflict, manoeuvre: ManoeuvreKind, value: float) -> Case | None:
    """Add a re-checked resolution to the case base; return ``None`` if it is already known."""
    path = Path(path)
    cases = load_cases(path)
    encounter = classify_encounter(conflict)
    for case in cases:
        if (case.encounter, case.vertical_distance_ft, case.manoeuvre, case.value) == (
            encounter,
            conflict.vertical_distance_ft,
            manoeuvre,
            value,
        ):
            return None

    ids = {case.case_id for case in cases}
    number = len(cases) + 1
    while f"C{number:03d}" in ids:
        number += 1
    new_case = Case(
        case_id=f"C{number:03d}",
        encounter=encounter,
        vertical_distance_ft=conflict.vertical_distance_ft,
        manoeuvre=manoeuvre,
        value=value,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    records = [case.model_dump(mode="json") for case in [*cases, new_case]]
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)  # atomic: a crash mid-write never leaves a truncated case base
    return new_case
