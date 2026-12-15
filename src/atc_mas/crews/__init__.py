"""CrewAI crews for the ATC MAS.

Each crew package separates ``agents.py``, ``tasks.py`` and ``crew.py``
(plain-Python CrewAI pattern). Crews are only *built* on demand by the
``build_*_crew()`` factories; building does not call an LLM, ``kickoff()``
does. The deterministic CLI and tests never kick off a crew.

Crews:

1. ``data_management``       — load, validate, normalise inputs.
2. ``airspace_restrictions`` — check flight plans against active airspace restrictions.
3. ``surveillance_conflict`` — run deterministic detection, summarise findings.
4. ``tactical_resolution``   — plan flight changes and alternate routes.
5. ``reporting``             — compose a narrative report summary.
"""
