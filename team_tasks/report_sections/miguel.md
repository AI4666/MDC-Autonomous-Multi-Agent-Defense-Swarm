# Report section — Miguel Martinez (Part 1: PlannerAgent — A* Search & CSP Scheduling)

> **DRAFT written by Miguel's AI assistant on Nov 28 from the code and results.** Miguel: edit as needed.
> Numbers come from `python run_part5.py --scenario all` (`docs/evaluation_results.json`).

## 1. Instructor feedback on Part 1 and what we changed

> Feedback: "Solid effort on Part 1 Project Proposal & Dataset Exploration (Weeks 1–2), with some
> requirements partially met. Next time, document your design decisions and tests clearly, and check
> the rubric before submitting." — Dr. Martins Idahosa

Changes we made while integrating Part 1 into Part 5:

- **Documented design decisions clearly.** The `PlannerAgent` docstring now states the three methods
  used: greedy nearest-available-robot auction for allocation, space-time A\* for conflict-free routes,
  and Part 1's MRV + backtracking with forward checking CSP solver to verify the time-slot schedule.
  Every allocation and CSP check is logged to `decision_log.jsonl` with node and backtrack counts.
- **Added automated tests.** Three new `pytest` tests verify that all 14 scenario jobs produce
  conflict-free routes (no shared `(r, c, t)` cells or head-on swaps), that the CSP schedule check
  passes for the full scenario, and that the CSP correctly detects an overlapping job assignment.
- **Checked the rubric.** The rubric asks that "Search/CSP … all run inside the swarm." Part 1's CSP
  solver was not used anywhere in the original swarm. Now it runs after every batch allocation and
  posts a `CSP_SCHEDULE_CHECK` message to the blackboard.

## 2. How Part 1 works inside the swarm

The `PlannerAgent` receives a list of validated jobs from the `RequestAgent` and assigns each job to
one of three robots using a greedy nearest-available-robot auction: for each job, the robot whose
(time-free + Manhattan distance to the pickup) is smallest wins the bid. Routes from pickup to
delivery are computed with **space-time A\***, which searches over `(row, column, timestep)` states
and checks a vertex reservation table `{(r, c, t)}` and an edge-swap table to guarantee no two
robots occupy the same cell or swap cells at the same timestep.

After allocation, the agent builds a **CSP** to verify the schedule. Each job is a variable whose
value is its `(robot, start_t, end_t)` slot. The constraints enforce that no robot holds two
overlapping time slots and that no pickup occurs before the job's release time. The CSP is solved
with Part 1's `backtrack_fc` (MRV variable ordering + forward checking). A `CSP_SCHEDULE_CHECK`
message is posted to the blackboard with `consistent`, `nodes` and `backtracks`. In all scenarios
the check passed with 0 backtracks (14 jobs per run; 22 in the no-safety ablation, where malicious
requests are not filtered), confirming the greedy auction already
produces a conflict-free schedule.

Design choice: we use the CSP as a **verifier**, not an allocator, because the greedy auction is
fast (O(n·k) for n jobs and k robots) and has never produced a conflict in our scenarios. If it
did, the CSP result would flag it immediately.

## 3. Normal scenario and 1-vs-3-robot ablation results

| Scenario | Robots | On-Time % | Path Cost | Collisions | Avg Slack (min) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `normal` | 3 | 100.0% | 372 | 0 | 29.8 |
| `ablation_1_robot` | 1 | 100.0% | 378 | 0 | 25.1 |
| `rush_3_robots` | 3 | 100.0% | 309 | 0 | 23.6 |
| `rush_1_robot` | 1 | 21.4% | 378 | 0 | −97.6 |

At the real request rate (14 jobs spread over 12 hours), even a single robot delivers everything on
time because there is enough idle time between jobs. The difference shows under load: when the same
14 requests arrive 6× closer together (rush hour), the single robot can only serve them one at a
time. Each new job waits behind the current delivery, and the queue grows faster than the robot can
drain it. Result: 11 of 14 deliveries are late (average 98 minutes behind deadline). Three robots
share the load, so no queue builds up and all 14 jobs arrive on time.

**Weakness:** the greedy auction does not look ahead. If two jobs leave from nearby pickups but go to
opposite ends of campus, the auction may assign the closer robot to the first job it sees, even if
swapping the two assignments would save total travel. With 14 jobs and 3 robots this has not caused
a problem, but under higher load a full CSP allocation (Part 1's solver assigning jobs to robots,
not just verifying) could reduce total path cost.

## 4. Reflection: Part 1 → Part 5

In Part 1, A\* found one path for one robot on a static grid, and the CSP scheduled time slots
offline. In Part 5, A\* runs in a space-time dimension shared by three robots whose paths must not
collide, and the CSP verifies the live schedule after a greedy auction. The jump was from a textbook
exercise to a real-time planning layer inside a team of six agents. Next I would replace the greedy
auction with a CSP-based allocator that minimizes total path cost, and add time windows so the
Planner can negotiate deadlines with the Safety Supervisor.

## References used (APA 7)

- Russell, S., & Norvig, P. (2020). *Artificial intelligence: A modern approach* (4th ed.). Pearson.
- Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). A formal basis for the heuristic determination of minimum cost paths. *IEEE Transactions on Systems Science and Cybernetics*, *4*(2), 100–107.
- Kumar, V. (1992). Algorithms for constraint-satisfaction problems: A survey. *AI Magazine*, *13*(1), 32–44.
