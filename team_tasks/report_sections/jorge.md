# Report section — Jorge A. Mendoza (Part 4: RiskAgent + DefenseAgent, Safety Supervisor)

> **DRAFT written by Jorge's AI assistant on Nov 27 from the code and results.** Jorge: edit as needed and fill
> in section 1. Numbers come from `python run_part5.py --scenario all` and `python -m swarm.agents.defense_agent`.

## 1. Instructor feedback on Part 4 and what we changed
> Feedback: "[TO FILL: quote or paraphrase the comment from Canvas → Grades → Part 4]"
> Change: [TO FILL: what changed because of it]

Changes we made while integrating:
- The Bayes net and minimax used to be standalone offline experiments. Now they make live decisions.
- The Defense Agent's docstring used to claim Q-learning that didn't exist. Q-learning is now really trained and used.

## 2. How Part 4 works inside the swarm
**RiskAgent.** Exact inference over the Part 4 Bayesian network (Weather → Wet sensor, Weather → Obstacle →
LiDAR). For every proposed move it computes P(obstacle | weather, wet, LiDAR alarm) and sends it to the Safety
Supervisor, which vetoes the move if the risk is ≥ τ = 0.60. In the simulation the LiDAR is noisy: alarms are
sampled from the same network's probabilities, so the agent faces realistic false alarms.

**DefenseAgent.** When the blocking robot is within two cells and on the robot's next cells, the agent runs depth-3
alpha-beta minimax (robot = max player, blocker = min player). The Planner then replans around the blocker's
corridor. If minimax finds no non-losing move, the agent falls back to a tabular **Q-learning** evasion policy (the
Part 4 `QLearningAgent`), trained offline with a fixed seed on the campus grid.

**Safety Supervisor.** Checks four invariants before every move, owns the kill-switch, and sends unsafe situations to
a human approval queue.

## 3. Results and what they mean
**Why τ = 0.60.** The network's posterior takes only four values: 0.016 (clear, no alarm), 0.132 (rain, no alarm),
0.656 (rain + alarm) and 0.825 (clear + alarm). Any τ between 0.132 and 0.656 vetoes exactly the alarms. The
sweep on the Rain scenario confirms it:
- τ = 0.10: every move is vetoed and robots freeze (0% on time).
- τ = 0.50 or 0.60: 100% on time, 0 collisions.
- τ = 0.70 or 0.90: rain alarms are ignored, and robots drive into hazards 11 times.

0.60 sits inside the safe window with margin.

**Adversary.** The blocker forced 8 replans (Adversary) and 7 (Attack), with 0 collisions. With the safety layer
and Defense Agent off, the same blocker caused 5 collisions, and 3 jobs were never delivered because nothing
triggered a replan.

**Q-learning (held-out, 500 new episodes).** It reached the goal 396 times and was caught 12 times. Heading
straight for the goal reached it 307 times and was caught 192 times. **Honest note:** in the four scenarios
minimax always found a safe move (14 evasions), so the Q-learning fallback never fired there. It's a tested backup,
not part of the headline numbers.

**Kill-switch.** In the Attack run it was engaged for 10 steps and no robot moved. With the safety layer off,
robots moved 30 times during the same drill.

## 4. Reflection: Part 4 → Part 5
In Part 4 probabilities and game trees were answers to exercises. In Part 5 they had to make decisions under time
pressure, next to other agents. The threshold sweep showed that "justifying a threshold" means showing what breaks
on each side of it. Next: test several coordinated blockers and learn the threshold per area of campus.

## References used
- Russell, S., & Norvig, P. (2020). *Artificial intelligence: A modern approach* (4th ed.). Pearson.
- Amodei, D., et al. (2016). Concrete problems in AI safety. arXiv. https://arxiv.org/abs/1606.06565
