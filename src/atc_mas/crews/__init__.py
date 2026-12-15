"""CrewAI crews for the ATC MAS.

Each crew package separates ``agents.py``, ``tasks.py`` and ``crew.py``
(plain-Python CrewAI pattern). Crews are only *built* on demand by the
``build_*_crew()`` factories; building does not call an LLM, ``kickoff()``
does. The deterministic CLI and tests never kick off a crew.

Crews:

1. ``data_management``       — load, validate, normalise inputs.
2. ``surveillance_conflict`` — run deterministic detection, summarise findings.
3. ``case_memory``           — retrieve past resolutions; retain re-checked ones.
4. ``tactical_resolution``   — plan flight changes and alternate routes.
5. ``reporting``             — compose a narrative report summary.
"""
