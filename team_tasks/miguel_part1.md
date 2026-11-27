# Miguel Martinez — Part 1: PlannerAgent (A* search + CSP scheduling)

**Branch:** `feat/miguel-part1` · **Scenario you present:** Normal + the 1-robot-vs-3-robots ablation · **Slides:** 3 and 9

## You own
- `swarm/agents/planner_agent.py`
- `swarm/csp_schedule.py` (new file you will create)
- `tests/test_part1_planner.py`
- `team_tasks/report_sections/miguel.md`

## Why this matters (grading)
The rubric gives 30 points for "Search/CSP ... all run inside the swarm". Today the Planner uses
space-time A* and a greedy auction, but **Part 1's CSP solver is not used anywhere**. Your job is to make
Part 1's CSP actually run inside the swarm and prove the routes are conflict-free.

## Tasks
### Before you start
- [ ] Find the instructor's feedback on your Part 1 submission (Canvas → Grades → Part 1 → comments). Save it.
- [ ] Look at `prior_parts/part1_search_csp/csp_scheduler.py` (MRV + backtracking with forward checking).

### Code (with your AI assistant)
- [ ] **CSP time-slot check.** Port Part 1's `backtrack_fc` and `mrv_variable` into `swarm/csp_schedule.py`. After the
      PlannerAgent allocates jobs, build a CSP that verifies the schedule. Variables are the jobs. Each job's
      value is its (robot, start, end) slot. Constraints: no robot holds two overlapping jobs, and no pickup
      happens before the job's release time. Solve it with the Part 1 solver. Post a
      `CSP_SCHEDULE_CHECK` message to the blackboard with the result and the solver's node and backtrack counts.
- [ ] Update the PlannerAgent docstring so it states the method honestly: *greedy nearest-available-robot
      auction for allocation, space-time A\* for routes, Part 1 CSP to verify the time-slot schedule.*

### Tests (in `tests/test_part1_planner.py`)
- [ ] `test_allocated_routes_are_conflict_free`: allocate all 14 valid jobs from `scenario_part5.json` and assert
      no two robots share an `(r, c, t)` cell and no two robots swap cells between t and t+1.
- [ ] `test_csp_schedule_check_passes_for_scenario`: the CSP check finds the allocation consistent.
- [ ] `test_csp_schedule_check_detects_overlap`: give one robot two overlapping jobs and assert the CSP reports a conflict.

### Report & slides
- [ ] Write `team_tasks/report_sections/miguel.md` from [the template](report_sections/TEMPLATE.md). Cover
      Part 1 feedback, how the Planner works, and the **Normal** scenario plus the **1 vs 3 robots** ablation. Key
      fact: at normal demand 1 robot keeps up (100% on time), but at rush-hour demand 1 robot drops to
      about 21% on time while 3 robots stay at 100%. Explain why: queueing.
- [ ] Send Jorge the updated numbers for slides 3 and 9 (or edit the slide text in a message).

## Prompt for your AI assistant (copy everything in the box)
```text
I'm Miguel, a student on a 4-person team. Read CLAUDE.md, team_tasks/README.md and
team_tasks/miguel_part1.md first, then prior_parts/part1_search_csp/csp_scheduler.py and
swarm/agents/planner_agent.py.

My job is the "Code" and "Tests" checklists in team_tasks/miguel_part1.md: port my Part 1 CSP solver into
swarm/csp_schedule.py, use it inside PlannerAgent to verify the time-slot schedule, and add the three tests.
Only edit the files listed under "You own". Do not change scenario_part5.json, the simulator, or other agents.
Never hard-code or fake results.

Work in small steps and explain each step to me in plain language before you do it. After the code is done,
run `python -m pytest -q` and `python run_part5.py --scenario all` and show me the output. Then help me
draft team_tasks/report_sections/miguel.md from the template. Ask me for my instructor's Part 1 feedback
when you get to section 1. Finally, commit to my branch feat/miguel-part1 with a clear message and push,
but ask me before you push.
```

## Done when
- [ ] `python -m pytest -q` passes (20 existing + your 3 new tests)
- [ ] `python run_part5.py --scenario all` runs and the log contains `CSP_SCHEDULE_CHECK`
- [ ] Branch pushed, pull request opened, report section sent to Jorge
- [ ] You can answer in Q&A: *"How do you guarantee two robots are never in the same cell?"* (reservation
      table in space-time A\* + Safety Supervisor INV-2 as a runtime backstop) and *"Why greedy instead of an auction/CSP for allocation?"*
