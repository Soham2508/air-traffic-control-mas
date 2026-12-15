# Architecture Documentation: ATC Conflict Detection & Resolution System

## 1. System Overview
The Air Traffic Control Multi-Agent System (ATC-MAS) is a batch-processing, simulated decision-support architecture designed to detect separation conflicts between scheduled aircraft trajectories and prepare reporting and tactical resolution options.

> [!CAUTION]
> This system is an academic simulation for URV Multi-Agent Systems practical work. It is **not** an operational ATC tool and issues no real-world clearances.

## 2. Architecture & Data Flow

```mermaid
flowchart TD
    IN["Inputs: GraphML airspace, aircraft JSON, flight plans JSON"] --> DM["1. Data Management"]
    DM --> RA{"Router A: inputs valid?"}
    RA -- "invalid_input" --> REP["5. Reporting"]
    RA -- "input_valid" --> SC["2. Surveillance & Conflict"]
    SC --> RB{"Router B: conflicts found?"}
    RB -- "no_resolution_needed" --> REP
    RB -- "resolution_needed" --> CMR["3. Case Memory: retrieve"]
    CMR --> TR["4. Tactical Resolution (T5 not implemented yet)"]
    TR --> RC2["2. Surveillance & Conflict: re-check amended plans"]
    RC2 --> RC{"Router C: re-check clean?"}
    RC -- "retry_resolution (attempt < 2)" --> TR
    RC -- "all_resolved" --> CMS["3. Case Memory: retain"]
    RC -- "not_cleared" --> REP
    CMS --> REP
    REP --> OUT["Outputs: conflict_result.json & atc_report.md"]
```

## 3. Key Components
1. **Domain Models (`src/atc_mas/models.py`)**:
   - Pydantic models for `Aircraft`, `FlightPlan`, `TrajectoryPoint`, `Conflict`, `ConflictDetectionResult`, and the case base (`Case`).
   - Structured `ValidationIssue` tracking to ensure invalid data is never mistakenly treated as a zero-conflict scenario.
2. **Deterministic Conflict Detection (`src/atc_mas/tools/conflict_detection.py`)**:
   - Pure mathematical implementation ported from `notebooks/reference/ConflictDetection.ipynb`.
   - 4D trajectory projection and closest horizontal approach calculations.
   - Separation thresholds: 5.0 NM horizontal and 1,000 ft vertical.
3. **Crews (`src/atc_mas/crews/`)**:
   - `data_management`: Loads and verifies scenario data integrity.
   - `surveillance_conflict`: Runs deterministic conflict detection.
   - `case_memory`: Retrieves similar past resolutions from the case base and retains re-checked ones (`tools/case_memory.py`).
   - `tactical_resolution`: Interface placeholder for Task 2 maneuver planning.
   - `reporting`: Assembles structured findings and executive summaries.
4. **Flow & Routers (`src/atc_mas/main.py`, logic in `src/atc_mas/flows/routing.py`)**:
   - Routers A, B and C decide on deterministic results only (validation issues, detected conflicts, re-check), with at most 2 planning attempts.
   - `crewai flow plot` writes the diagram to `docs/task2/flow_plot/atc_flow.html`.
5. **CLI (`src/atc_mas/cli.py`)**:
   - Run deterministic detection directly without needing any LLM API keys:
     ```bash
     python -m atc_mas detect --airspace data/input/sample_airspace.graphml --aircraft data/input/sample_aircraft.json --flight-plans data/input/sample_conflict_flight_plans.json
     ```

## 4. Scaffold Status & Deferred Work
- **Implemented**: Full data loaders, strict validation, deterministic conflict detection tool, CLI, report generator, CrewAI Flow/Crew skeleton, and 100% test coverage of reference notebook test cases.
- **Not implemented yet (planned for the final delivery)**: Tactical maneuver planning algorithms (`propose_resolutions`). Proposals currently return `NOT_IMPLEMENTED` and are explicitly marked as unresolved.

