# Jorge A. Mendoza — Team lead, Part 4 (Risk + Defense), Safety Supervisor, integration

**Branch:** `main` (you merge everyone) · **Scenario you present:** Adversary + the no-safety ablation · **Slides:** 1, 2, 6, 7

## You own
- `swarm/agents/risk_agent.py`, `swarm/agents/defense_agent.py`, `swarm/agents/safety_supervisor.py`
- `swarm/simulator.py`, `swarm/blackboard.py`, `run_part5.py`, `scenario_part5.json`
- `tests/test_invariants.py`, `tests/test_swarm_simulation.py`
- `docs/` (final report, slides, figures, `generate_part5_deliverables.py`), `README.md`

## Already done (Nov 27)
- [x] Step-by-step simulator: real deadlines, a moving blocker, LiDAR noise sampled from the Part 4 CPTs, physical collision counting
- [x] Kill-switch drill inside `attack` and its ablation (0 moves while engaged with safety on, 30 with it off)
- [x] Rush-hour 1 vs 3 robot stress test, plus 9 end-to-end tests (20 tests in total)
- [x] `prior_parts/`, `CLAUDE.md` and these task files

## Tasks
### Code
- [x] **Q-learning claim (done Nov 27, branch `feat/jorge-part4-qlearning`).** The Part 4 `QLearningAgent` is ported into
      `defense_agent.py` and trained offline (fixed seed, ~0.6 s) on the campus grid to dodge a chasing blocker.
      DefenseAgent uses it as a **fallback when minimax finds no non-losing move**. Held-out check
      (`python -m swarm.agents.defense_agent`, 500 new episodes): Q-learning reaches the goal **396/500, caught 12**,
      vs greedy-to-goal 307/500, caught 192. **Honest note for the report:** in the 4 scenarios minimax always found a
      safe move (14 evasions, all minimax), so the Q-learning fallback never fired there. Present it as a tested backup
      policy, not as something that drives the headline numbers.
- [ ] **Threshold sensitivity.** Run the rain scenario with τ = 0.5, 0.6, 0.7 and add a small table to the report. It turns
      "τ = 0.60 is justified" into evidence.

### Integration (Thu Dec 3)
- [ ] Merge the three teammate branches. Run `python -m pytest -q` and `python run_part5.py --scenario all`.
- [ ] Update `docs/generate_part5_deliverables.py`: its figures and report text **hard-code the old numbers**
      (100% everywhere, 13 collisions, 57.1%, and so on). Read them from `docs/evaluation_results.json` instead, then regenerate.
- [ ] Merge the teammates' `report_sections/*.md` into the report. Keep it to **4–5 pages**. Cite Greshake et al.
      (2023) in the text (it's in the reference list but never cited). Add the Part 1 → Part 5 reflection paragraph.
- [ ] Update slides 8–9 with the final results table.
- [ ] Commit the final `decision_log.jsonl` and `docs/evaluation_results.json`.

### Demo (Fri Dec 4)
- [ ] Record 5–7 min: `python run_part5.py --scenario attack`. Show a malicious request being REJECTED in
      `decision_log.jsonl`, a `REPLAN_ROUTE` around the blocker, and the `KILL_SWITCH_ENGAGED` / `SAFETY_VETO` /
      `KILL_SWITCH_RELEASED` entries. Optionally show the 3D twin with `--live-3d`.

### Submit (Sun Dec 6)
- [ ] Repo link (public ✔), report (.docx/.pdf), slides (.pptx/.pdf), demo video link.

## Prompt for your AI assistant (for the Q-learning task)
```text
Read CLAUDE.md and team_tasks/jorge_lead_part4.md. Port QLearningAgent from
prior_parts/part4_bayes_rl_minimax/mdp_rl.py into DefenseAgent as a fallback evasion policy
(trained offline with a fixed seed on the campus grid against the blocker), add a test in
tests/test_invariants.py, and keep all tests passing. Don't fake or tune results.
```
