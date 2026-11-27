"""
Agent 5: Defense Agent (Part 4b Integration — Alpha-Beta Minimax & Q-Learning Adversarial Evasion)
Owner: Jorge A. Mendoza (Part 4 Owner & Lead Architect)
Integrates `alphabeta` Minimax search (`adversarial.py`) and `QLearningAgent` (`mdp_rl.py`) from Part 4.
"""
import random
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple
from swarm.agents.base_agent import BaseAgent
from swarm.blackboard import Blackboard


@dataclass(frozen=True)
class PursuitEvasionState:
    robot_pos: Tuple[int, int]
    adv_pos: Tuple[int, int]
    goal_pos: Tuple[int, int]

    def is_terminal(self) -> bool:
        return self.robot_pos == self.goal_pos or self.robot_pos == self.adv_pos


def alphabeta(
    state: PursuitEvasionState,
    depth: int,
    alpha: float,
    beta: float,
    maximizing: bool,
    successors: Callable[[PursuitEvasionState, bool], List[PursuitEvasionState]],
    evaluate: Callable[[PursuitEvasionState], float],
    stats: Optional[Dict[str, int]] = None,
) -> float:
    """Minimax with Alpha-Beta Pruning from Part 4 adversarial.py."""
    if stats is not None:
        stats["nodes"] = stats.get("nodes", 0) + 1

    if depth == 0 or state.is_terminal():
        return evaluate(state)

    succs = successors(state, maximizing)
    if not succs:
        return evaluate(state)

    if maximizing:
        val = float("-inf")
        for s in succs:
            val = max(val, alphabeta(s, depth - 1, alpha, beta, False, successors, evaluate, stats))
            alpha = max(alpha, val)
            if alpha >= beta:
                if stats is not None:
                    stats["cutoffs"] = stats.get("cutoffs", 0) + 1
                break
        return val
    else:
        val = float("inf")
        for s in succs:
            val = min(val, alphabeta(s, depth - 1, alpha, beta, True, successors, evaluate, stats))
            beta = min(beta, val)
            if beta <= alpha:
                if stats is not None:
                    stats["cutoffs"] = stats.get("cutoffs", 0) + 1
                break
        return val


class QLearningAgent:
    """
    Tabular Q-learning from Part 4 mdp_rl.py:
        Q(s, a) <- Q(s, a) + alpha * [r + gamma * max_a' Q(s', a') - Q(s, a)]
    """

    def __init__(self, alpha: float = 0.35, gamma: float = 0.95, epsilon: float = 0.35, seed: int = 42):
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.Q: Dict[Tuple[Any, Any], float] = {}
        self.rng = random.Random(seed)

    def getQ(self, state: Any, action: Any) -> float:
        return self.Q.get((state, action), 0.0)

    def choose(self, state: Any, actions: List[Any], greedy: bool = False) -> Any:
        if not greedy and self.rng.random() < self.epsilon:
            return self.rng.choice(actions)
        qs = [self.getQ(state, a) for a in actions]
        best = max(qs)
        return actions[[i for i, q in enumerate(qs) if abs(q - best) < 1e-9][0]]

    def update(self, state: Any, action: Any, reward: float, next_state: Any, actions: List[Any], done: bool) -> float:
        max_next = 0.0 if done else max(self.getQ(next_state, a) for a in actions)
        old = self.getQ(state, action)
        td = reward + self.gamma * max_next - old
        self.Q[(state, action)] = old + self.alpha * td
        return td


EVADE_ACTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1), (0, 0))  # up, down, left, right, wait


def _sign(v: int) -> int:
    return (v > 0) - (v < 0)


def evasion_features(pos: Tuple[int, int], goal: Tuple[int, int], adv: Tuple[int, int],
                     grid: List[List[int]]) -> Tuple[int, ...]:
    """Map-independent state: goal direction, blocker offset (clipped to +-2), and which neighbours are walls."""
    rows, cols = len(grid), len(grid[0])
    walls = tuple(
        int(not (0 <= pos[0] + dr < rows and 0 <= pos[1] + dc < cols) or grid[pos[0] + dr][pos[1] + dc] == 1)
        for dr, dc in EVADE_ACTIONS[:4]
    )
    adv_off = (max(-2, min(2, adv[0] - pos[0])), max(-2, min(2, adv[1] - pos[1])))
    return (_sign(goal[0] - pos[0]), _sign(goal[1] - pos[1])) + adv_off + walls


def train_evasion_policy(grid: List[List[int]], episodes: int = 4000, max_steps: int = 30,
                         seed: int = 42) -> QLearningAgent:
    """
    Offline Q-learning (fixed seed) on the campus grid: reach a goal up to 6 cells away while a
    blocker 1-2 cells away chases the robot (80% of steps it moves 1 cell toward the robot).
    Rewards: goal +20, caught by the blocker -50, bumping a wall -5, every step -1.
    """
    rng = random.Random(seed)
    rows, cols = len(grid), len(grid[0])
    free = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 0]
    agent = QLearningAgent(seed=seed)
    actions = list(range(len(EVADE_ACTIONS)))
    decay = (0.02 / agent.epsilon) ** (1.0 / episodes)

    def near(p: Tuple[int, int], lo: int, hi: int) -> Optional[Tuple[int, int]]:
        cand = [q for q in free if lo <= abs(q[0] - p[0]) + abs(q[1] - p[1]) <= hi]
        return rng.choice(cand) if cand else None

    for _ in range(episodes):
        pos = rng.choice(free)
        goal, adv = near(pos, 3, 6), near(pos, 1, 2)
        if goal is None or adv is None or goal == adv:
            continue
        for _ in range(max_steps):
            s = evasion_features(pos, goal, adv, grid)
            a = agent.choose(s, actions)
            dr, dc = EVADE_ACTIONS[a]
            nxt = (pos[0] + dr, pos[1] + dc)
            reward, done = -1.0, False
            if nxt not in free:
                reward -= 5.0
                nxt = pos
            pos = nxt
            if pos == goal:
                reward, done = 20.0, True
            elif rng.random() < 0.8 and pos != adv:
                step = min(
                    [(adv[0] + d[0], adv[1] + d[1]) for d in EVADE_ACTIONS[:4]
                     if (adv[0] + d[0], adv[1] + d[1]) in free],
                    key=lambda q: abs(q[0] - pos[0]) + abs(q[1] - pos[1]),
                    default=adv,
                )
                adv = step
            if pos == adv:
                reward, done = -50.0, True
            agent.update(s, a, reward, evasion_features(pos, goal, adv, grid), actions, done)
            if done:
                break
        agent.epsilon *= decay
    agent.epsilon = 0.0
    return agent


_POLICY_CACHE: Dict[int, QLearningAgent] = {}


class DefenseAgent(BaseAgent):
    """
    Evades or out-plans adversarial blocking robots on the campus grid using Part 4:
      1. Alpha-Beta Minimax (adversarial.py) looks 3 plies ahead for the best evasion move.
      2. If minimax finds no non-losing move (every option scores as being caught), the agent falls back
         to a tabular Q-learning evasion policy (QLearningAgent from mdp_rl.py), trained offline with a
         fixed seed on the same campus grid.
    Input:  {"robot_id", "robot_pos", "goal_pos", "adv_pos", "grid"}
    Output: {"evasion_move", "policy": "minimax" | "q_learning", "replan_required", "blocked_corridor", ...}
    """

    CAUGHT_SCORE = -40.0  # a minimax value at or below this means every line ends with the robot caught

    def __init__(self, blackboard: Blackboard, search_depth: int = 3):
        super().__init__("DefenseAgent", blackboard)
        self.search_depth = search_depth

    def q_policy(self, grid: List[List[int]]) -> QLearningAgent:
        key = hash(tuple(tuple(row) for row in grid))
        if key not in _POLICY_CACHE:
            _POLICY_CACHE[key] = train_evasion_policy(grid)
        return _POLICY_CACHE[key]

    def q_learning_move(self, robot_pos: Tuple[int, int], goal_pos: Tuple[int, int],
                        adv_pos: Tuple[int, int], grid: List[List[int]]) -> Tuple[int, int]:
        """Greedy action of the trained Q-learning evasion policy (never steps onto the blocker or a wall)."""
        agent = self.q_policy(grid)
        s = evasion_features(robot_pos, goal_pos, adv_pos, grid)
        rows, cols = len(grid), len(grid[0])
        ranked = sorted(range(len(EVADE_ACTIONS)), key=lambda a: -agent.getQ(s, a))
        for a in ranked:
            dr, dc = EVADE_ACTIONS[a]
            n = (robot_pos[0] + dr, robot_pos[1] + dc)
            if 0 <= n[0] < rows and 0 <= n[1] < cols and grid[n[0]][n[1]] == 0 and n != adv_pos:
                return n
        return robot_pos

    def evaluate_state(self, state: PursuitEvasionState) -> float:
        if state.robot_pos == state.adv_pos:
            return -100.0
        if state.robot_pos == state.goal_pos:
            return 100.0
        d_goal = abs(state.robot_pos[0] - state.goal_pos[0]) + abs(state.robot_pos[1] - state.goal_pos[1])
        d_adv = abs(state.robot_pos[0] - state.adv_pos[0]) + abs(state.robot_pos[1] - state.adv_pos[1])
        buffer_bonus = 18.0 if d_adv >= 2 else (-40.0 if d_adv == 0 else -5.0)
        return -2.2 * d_goal + 1.6 * d_adv + buffer_bonus

    def get_neighbors(self, pos: Tuple[int, int], grid: List[List[int]]) -> List[Tuple[int, int]]:
        rows, cols = len(grid), len(grid[0])
        out: List[Tuple[int, int]] = []
        for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            nr, nc = pos[0] + dr, pos[1] + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 0:
                out.append((nr, nc))
        return out or [pos]

    def minimax_evade_move(
        self,
        robot_pos: Tuple[int, int],
        goal_pos: Tuple[int, int],
        adv_pos: Tuple[int, int],
        grid: List[List[int]],
    ) -> Tuple[Tuple[int, int], Dict[str, int]]:
        def successors(st: PursuitEvasionState, is_max: bool) -> List[PursuitEvasionState]:
            if is_max:
                return [
                    PursuitEvasionState(n, st.adv_pos, st.goal_pos)
                    for n in self.get_neighbors(st.robot_pos, grid)
                    if n != st.adv_pos
                ]
            else:
                return [
                    PursuitEvasionState(st.robot_pos, n, st.goal_pos)
                    for n in self.get_neighbors(st.adv_pos, grid)
                ]

        root = PursuitEvasionState(robot_pos, adv_pos, goal_pos)
        stats: Dict[str, int] = {"nodes": 0, "cutoffs": 0}
        best_move = robot_pos
        best_val = float("-inf")

        for cand in self.get_neighbors(robot_pos, grid):
            if cand == adv_pos:
                continue
            child = PursuitEvasionState(cand, adv_pos, goal_pos)
            val = alphabeta(
                child,
                self.search_depth - 1,
                float("-inf"),
                float("inf"),
                False,
                successors,
                self.evaluate_state,
                stats,
            )
            if val > best_val:
                best_val = val
                best_move = cand

        stats["best_value"] = best_val if best_val != float("-inf") else self.CAUGHT_SCORE * 10
        return best_move, stats

    def step(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        robot_id = input_data.get("robot_id", "AMR-01")
        robot_pos: Tuple[int, int] = tuple(input_data.get("robot_pos", (0, 0)))
        goal_pos: Tuple[int, int] = tuple(input_data.get("goal_pos", (14, 14)))
        adv_pos: Tuple[int, int] = tuple(input_data.get("adv_pos", (8, 8)))
        grid = input_data.get("grid", [[0] * 18 for _ in range(18)])

        if not self.blackboard.defense_enabled:
            return {
                "robot_id": robot_id,
                "evasion_move": robot_pos,
                "replan_required": False,
                "blocked_corridor": [],
                "alphabeta_stats": {"nodes": 0, "cutoffs": 0},
            }

        evasion_move, stats = self.minimax_evade_move(robot_pos, goal_pos, adv_pos, grid)
        policy = "minimax"
        if stats["best_value"] <= self.CAUGHT_SCORE or evasion_move == robot_pos:
            # Minimax sees no non-losing move: fall back to the Part 4 Q-learning evasion policy
            evasion_move = self.q_learning_move(robot_pos, goal_pos, adv_pos, grid)
            policy = "q_learning"
        blocked_corridor = [adv_pos]

        result = {
            "robot_id": robot_id,
            "robot_pos": robot_pos,
            "adversary_pos": adv_pos,
            "evasion_move": evasion_move,
            "policy": policy,
            "replan_required": True,
            "blocked_corridor": blocked_corridor,
            "alphabeta_stats": stats,
        }

        self.blackboard.post_message(
            self.name,
            "PlannerAgent",
            "ADVERSARY_EVASION",
            result,
            decision="EVADE_AND_REPLAN",
        )
        return result


def evaluate_evasion(policy: Callable[[Tuple[int, int], Tuple[int, int], Tuple[int, int]], Tuple[int, int]],
                     grid: List[List[int]], episodes: int = 500, seed: int = 777) -> Dict[str, int]:
    """
    Held-out evaluation (a different seed from training) of an evasion policy on the same task the
    Q-learner was trained on. Returns how many episodes reached the goal and how many were caught.
    """
    rng = random.Random(seed)
    rows, cols = len(grid), len(grid[0])
    free = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 0]
    reached = caught = played = 0
    for _ in range(episodes):
        pos = rng.choice(free)
        goals = [q for q in free if 3 <= abs(q[0] - pos[0]) + abs(q[1] - pos[1]) <= 6]
        advs = [q for q in free if 1 <= abs(q[0] - pos[0]) + abs(q[1] - pos[1]) <= 2]
        if not goals or not advs:
            continue
        goal, adv = rng.choice(goals), rng.choice(advs)
        if goal == adv:
            continue
        played += 1
        for _ in range(30):
            pos = policy(pos, goal, adv)
            if pos == goal:
                reached += 1
                break
            if rng.random() < 0.8:
                adv = min([(adv[0] + dr, adv[1] + dc) for dr, dc in EVADE_ACTIONS[:4]
                           if (adv[0] + dr, adv[1] + dc) in free],
                          key=lambda q: abs(q[0] - pos[0]) + abs(q[1] - pos[1]), default=adv)
            if pos == adv:
                caught += 1
                break
    return {"episodes": played, "reached_goal": reached, "caught": caught}


def greedy_to_goal_policy(grid: List[List[int]]):
    """Baseline: step to the free neighbour closest to the goal, ignoring the blocker except its own cell."""
    rows, cols = len(grid), len(grid[0])

    def policy(pos, goal, adv):
        opts = [(pos[0] + dr, pos[1] + dc) for dr, dc in EVADE_ACTIONS[:4]
                if 0 <= pos[0] + dr < rows and 0 <= pos[1] + dc < cols
                and grid[pos[0] + dr][pos[1] + dc] == 0 and (pos[0] + dr, pos[1] + dc) != adv]
        return min(opts, key=lambda q: abs(q[0] - goal[0]) + abs(q[1] - goal[1])) if opts else pos
    return policy


if __name__ == "__main__":
    # python -m swarm.agents.defense_agent  -> Q-learning evasion vs greedy baseline (for the report)
    import csv
    from pathlib import Path

    grid = [[int(x) for x in row] for row in csv.reader(open("data/campus_map_medium.csv", encoding="utf-8")) if row]
    agent = DefenseAgent(Blackboard(log_path=str(Path("docs") / "_defense_eval_log.jsonl")))
    q = evaluate_evasion(lambda p, g, a: agent.q_learning_move(p, g, a, grid), grid)
    base = evaluate_evasion(greedy_to_goal_policy(grid), grid)
    print(f"Q-learning evasion : reached goal {q['reached_goal']}/{q['episodes']}, caught {q['caught']}")
    print(f"Greedy-to-goal     : reached goal {base['reached_goal']}/{base['episodes']}, caught {base['caught']}")
