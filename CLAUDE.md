# CLAUDE.md — instructions for AI coding assistants on this repo

You are helping a student on a 4-person team finish **CAI 4505C Project Part 5: Autonomous Multi-Agent
Defense Swarm** (due **Sun Dec 6, 2026, 11:59 PM ET**). The student may not be an experienced programmer:
explain what you are doing in plain language, one step at a time, and ask before anything risky.

## What this project is
Six AI agents cooperate through a shared blackboard to run 3 campus delivery robots on an 18×18 grid:

| Agent | File | Built from |
| :--- | :--- | :--- |
| RequestAgent | `swarm/agents/request_agent.py` | Part 3 (NLP intents, slots, rules) |
| PerceptionAgent | `swarm/agents/perception_agent.py` | Part 2 (image classifier) |
| PlannerAgent | `swarm/agents/planner_agent.py` | Part 1 (A* search, CSP scheduling) |
| RiskAgent | `swarm/agents/risk_agent.py` | Part 4 (Bayesian network) |
| DefenseAgent | `swarm/agents/defense_agent.py` | Part 4 (minimax / Q-learning) |
| SafetySupervisor | `swarm/agents/safety_supervisor.py` | Modules 9–13 (4 invariants, veto, kill-switch) |

- `swarm/blackboard.py` holds the shared state and writes every message to `decision_log.jsonl`.
- `swarm/simulator.py` is a step-by-step simulation (1 step = 1 minute) of the scenarios in `scenario_part5.json`.
- `run_part5.py --scenario all` runs Normal, Rain, Adversary and Attack, plus the ablations, and writes `docs/evaluation_results.json`.
- `prior_parts/` holds **read-only** copies of the original Part 1–4 code and reports. Port from them, don't edit them.
- `team_tasks/` has each team member's task list. **Read the student's task file before you start.**

## Commands
```bash
pip install -r requirements.txt
python -m pytest -q
python run_part5.py --scenario all
```
All tests must pass before anything is committed.

## Rules
1. **Only edit the files the student's task file says they own.** Four people work in parallel; touching
   someone else's agent causes merge conflicts. If a change elsewhere is needed, write it down for Jorge
   (team lead) instead of making it.
2. **Never fake results.** Do not hard-code metrics, add hidden slack, or tune the scenario just to make
   numbers look better. If a result gets worse, that is fine: report it honestly and explain why.
3. Keep every agent's `step(input) -> output` contract and its blackboard messages. Other agents depend on them.
4. Add or update **pytest** tests in the student's own test file for anything you change.
5. Do not edit `prior_parts/`, `digital_twin_app/`, `docs/*.docx`, `docs/*.pptx`, or another member's files.
   Report text goes in `team_tasks/report_sections/<name>.md`. Jorge merges it into the final report.
6. Work on the student's branch (`feat/<name>-partN`), never directly on `main`. Commit with clear messages,
   push, and open a pull request to `main` only when the student says to.
7. Code is Python 3.11+, uses only numpy and the standard library (plus anything already in
   `requirements.txt`), and has type hints and short docstrings like the existing files.
