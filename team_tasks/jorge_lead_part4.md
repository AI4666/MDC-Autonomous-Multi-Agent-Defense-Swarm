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
- [x] **Threshold sensitivity (done Nov 27).** `run_part5.py --scenario all` sweeps τ = 0.10/0.50/0.60/0.70/0.90 on Rain
      (`docs/threshold_sensitivity.json`, Figure 4, report section "Safety and Responsible AI").
- [x] Rain hazards moved onto busy corridors (2,9) and (10,4). They used to sit off every route, so the camera never
      saw them. Mention this in Q&A if asked: it made the Rain test harder, not easier.

### Integration
- [x] Merge the three teammate branches (Nov 27).
- [x] `docs/generate_part5_deliverables.py` now reads every number from the result files and writes the report (title + 5 body
      pages + references, checked in Word) and the 10 slides. Re-run it whenever results change:
      `python run_part5.py --scenario all` then `python docs/generate_part5_deliverables.py`
      (if the .docx is open in Word it saves `_NEW.docx` instead, so close Word first).
- [ ] Fill the yellow **[TO FILL]** spots in the report: instructor name, team contributions, feedback per part, Part 1
      CSP sentence, and one reflection sentence. Do it in the generator text (`docs/generate_part5_deliverables.py`) so a
      re-run keeps it, or as the very last step directly in Word.
- [ ] Drafts for each person's part are in `team_tasks/report_sections/` (jaime.md, alexis.md, jorge.md): use them
      for speaker notes and to fill the feedback spots.
- [ ] Commit the final `decision_log.jsonl` and `docs/*.json` after the last run.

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
