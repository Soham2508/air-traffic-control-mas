# Air Traffic Control Multi-Agent System (ATC-MAS)

Initial repository scaffold for the URV Multi-Agent Systems practical work on Air Traffic Control Conflict Detection and Resolution.

---

## 1. Project Overview

The ATC-MAS system processes batch flight scenarios across a directed airspace graph. Its purpose is to:
1. Load and validate airspace structures (GraphML), aircraft performance, and flight plans (JSON).
2. Compute 4D aircraft trajectories and detect separation minimum violations (5.0 NM horizontal, 1,000 ft vertical) using deterministic trajectory calculations.
3. Coordinate five crews with a CrewAI Flow (`src/atc_mas/main.py`) and three routers: invalid input and conflict-free scenarios go straight to Reporting; conflicts go through Case Memory to Tactical Resolution, and the amended plans are re-checked, with at most 2 planning attempts.
4. Output structured analysis artifacts (`.json`) and human-readable Markdown ATC reports (`.md`).

---

## 2. Repository Layout

```text
atc-mas/
├── README.md                          # Project documentation and usage
├── pyproject.toml                     # Project packaging and dependencies
├── .gitignore                         # Git ignore definitions
├── .env.example                       # Environment configuration template
├── data/
│   ├── input/                         # Supplied input files
│   │   ├── sample_airspace.graphml
│   │   ├── sample_aircraft.json
│   │   ├── sample_conflict_flight_plans.json
│   │   ├── sample_no_conflict_flight_plans.json
│   │   ├── sample_conflict_2_flight_plans.json
│   │   └── sample_cases.json             # Sample case base for Case Memory
│   └── output/                        # Generated output JSON and reports
├── docs/
│   ├── architecture.md                # System design and component roles
│   └── task2/flow_plot/atc_flow.html  # Flow plot from `crewai flow plot`
├── notebooks/
│   └── reference/
│       └── ConflictDetection.ipynb    # Preserved original reference notebook
├── src/
│   └── atc_mas/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py                     # CLI entry point
│       ├── main.py                    # CrewAI Flow (routers A, B, C), kickoff() and plot()
│       ├── config.py                  # Single source of truth for thresholds
│       ├── models.py                  # Shared Pydantic domain models
│       ├── pipeline.py                # Deterministic execution pipeline
│       ├── validation.py              # Input schema and cross-file validation
│       ├── io/
│       │   ├── __init__.py
│       │   └── loaders.py             # Robust GraphML & JSON loaders
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── conflict_detection.py  # Pure trajectory conflict detection
│       │   ├── case_memory.py         # Case retrieval and retention (T7)
│       │   ├── maneuver_planning.py   # Placeholder tactical maneuver planner
│       │   └── crewai_tools.py        # CrewAI BaseTool adapter
│       ├── crews/
│       │   ├── common.py
│       │   ├── data_management/        # Airspace Loader and Flight Data Checker
│       │   ├── surveillance_conflict/  # Aircraft Tracker and Conflict Detector
│       │   ├── case_memory/            # Case Memory Analyst
│       │   ├── tactical_resolution/    # Flight Change Planner and Route Planner
│       │   └── reporting/              # ATC Reporter
│       ├── flows/
│       │   └── routing.py             # Pure routing logic for routers A, B, C
│       └── reporting/
│           ├── __init__.py
│           └── markdown_report.py     # Deterministic Markdown report renderer
└── tests/
    ├── unit/
    │   ├── test_loaders.py            # Validation & loader test suite
    │   ├── test_conflict_detection.py # Detection tests
    │   ├── test_routing.py            # Router A, B, C decisions
    │   ├── test_case_memory.py        # Case retrieval and retention
    │   ├── test_flow.py               # Flow paths: retry loop, no conflict, invalid input
    │   └── test_crew_llm.py           # LLM setup for OpenAI-compatible endpoints
    └── integration/
        └── test_sample_scenarios.py   # Integration tests for sample scenarios
```

---

## 3. Installation & Setup with `uv`

This repository uses [`uv`](https://docs.astral.sh/uv/) for Python package and virtual environment management.

### Prerequisites
- Install `uv` if not already installed:
  ```bash
  # Windows (PowerShell):
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  # Linux / macOS:
  # curl -LsSf https://astral.sh/uv/install.sh | sh
  ```

### Install Project & Dependencies

```bash
# Sync dependencies and install atc-mas in editable mode (including dev tools)
uv sync --all-extras
```

`uv` will automatically manage the `.venv` virtual environment and resolve dependencies with `uv.lock`.

---

## 4. Running the Deterministic CLI

No LLM API keys or credentials are required to run deterministic conflict detection.

```bash
# Run conflict detection on the 1-conflict sample scenario:
uv run python -m atc_mas detect \
  --airspace data/input/sample_airspace.graphml \
  --aircraft data/input/sample_aircraft.json \
  --flight-plans data/input/sample_conflict_flight_plans.json \
  --output data/output/conflict_result.json \
  --report data/output/atc_report.md

# Run on the 0-conflict sample scenario:
uv run python -m atc_mas detect \
  --airspace data/input/sample_airspace.graphml \
  --aircraft data/input/sample_aircraft.json \
  --flight-plans data/input/sample_no_conflict_flight_plans.json

# Run on the 2-conflict sample scenario:
uv run python -m atc_mas detect \
  --airspace data/input/sample_airspace.graphml \
  --aircraft data/input/sample_aircraft.json \
  --flight-plans data/input/sample_conflict_2_flight_plans.json
```

Outputs will be saved in `data/output/`:
- `conflict_result.json`: Detailed machine-readable JSON analysis.
- `atc_report.md`: Structured Markdown ATC summary report.

---

## 4b. Running the CrewAI Flow

```bash
uv run kickoff                      # sample conflict scenario, deterministic tools only (no LLM key)
ATC_MAS_RUN_CREWS=1 uv run kickoff  # also kick off each crew's LLM agents and print their answers
crewai flow plot                    # write the flow diagram to docs/task2/flow_plot/atc_flow.html
```

The LLM run needs a model in `.env` (see `.env.example`). For an OpenAI-compatible endpoint set
`OPENAI_BASE_URL`, `OPENAI_API_KEY` and `ATC_MAS_LLM_MODEL=openai/<model name>`.
A missing or broken case base (`data/output/cases.json`) never stops the run: it is ignored
with a warning.

---

## 5. Running Automated Tests

Run the full pytest suite via `uv`:

```bash
uv run pytest -v
```

All 48 unit and integration tests pass cleanly, verifying:
- GraphML & JSON loading, field validation, and error reporting.
- Sample scenarios producing exactly 1, 0, and 2 conflicts as expected.
- Rejection of unknown waypoints, missing edges, duplicate aircraft IDs, and short routes.
- Every router decision, the retry loop of the flow, and case retrieval and retention.

---

## 6. Multi-Agent System Architecture & Status

| Crew / Component | Status | Description |
|---|---|---|
| **Data Management Crew** | Implemented | Validates airspace graph and flight plans |
| **Surveillance & Conflict Crew** | Implemented | Executes deterministic separation monitoring |
| **Case Memory Crew** | Implemented | Retrieves similar past resolutions (`retrieve_cases`) and retains re-checked ones |
| **Tactical Resolution Crew** | Scaffold / Placeholder | Maneuver planning returns `NOT_IMPLEMENTED` |
| **Reporting Crew** | Implemented | Assembles structured results into reports |
| **ATC Flow & Routers** | Implemented | `main.py`: routers A, B, C with a retry loop (at most 2 attempts) |

### Key Assumptions & Safety Notes
- Lateral separation minimum: **5.0 NM**, Vertical separation minimum: **1,000 ft**.
- Maneuvers are **not** implemented in this initial scaffold; conflicts are accurately labeled as `UNRESOLVED`.
- Zero-conflict status is only produced if all inputs pass rigorous validation.
