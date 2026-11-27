"""
adversarial.py - Game-Theoretic Minimax, Alpha-Beta Pruning, & Expectimax for Pursuit-Evasion
Supports:
  1. Starter-compatible `minimax(state, depth, maximizing, successors, evaluate)` function.
  2. `alphabeta(state, depth, alpha, beta, maximizing, successors, evaluate)` with node-expansion instrumentation.
  3. `expectimax(state, depth, maximizing, successors, evaluate)` for stochastic/imperfect adversaries.
  4. `PursuitEvasionState` modeling a Delivery Robot (Maximizer / Evader) navigating to a campus delivery goal
     while an Adversarial Interceptor Agent (Minimizer / Pursuer) attempts to block or intercept its path.
"""

from typing import Callable, List, Tuple, Optional, Dict, Any
import numpy as np


# ----------------------------------------------------------------------
# 1. Starter-Compatible Minimax Search
# ----------------------------------------------------------------------
def minimax(
    state: Any,
    depth: int,
    maximizing: bool,
    successors: Callable[[Any], List[Any]],
    evaluate: Callable[[Any], float],
) -> float:
    """
    Standard recursive Minimax algorithm matching starter specification.
    """
    if depth == 0 or state.is_terminal():
        return evaluate(state)
    succs = successors(state)
    if not succs:
        return evaluate(state)
    if maximizing:
        return max(minimax(s, depth - 1, False, successors, evaluate) for s in succs)
    else:
        return min(minimax(s, depth - 1, True, successors, evaluate) for s in succs)


# ----------------------------------------------------------------------
# 2. Alpha-Beta Pruning & Instrumented Search Benchmark
# ----------------------------------------------------------------------
def alphabeta(
    state: Any,
    depth: int,
    alpha: float,
    beta: float,
    maximizing: bool,
    successors: Callable[[Any], List[Any]],
    evaluate: Callable[[Any], float],
    stats: Optional[Dict[str, int]] = None,
) -> float:
    """
    Minimax with Alpha-Beta Pruning. Tracks expanded nodes and cutoffs in `stats`.
    """
    if stats is not None:
        stats["nodes"] = stats.get("nodes", 0) + 1

    if depth == 0 or state.is_terminal():
        return evaluate(state)

    succs = successors(state)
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


def expectimax(
    state: Any,
    depth: int,
    maximizing: bool,
    successors: Callable[[Any], List[Any]],
    evaluate: Callable[[Any], float],
) -> float:
    """
    Expectimax search where the adversary (or stochastic environment) plays uniformly/probabilistically
    rather than strictly worst-case optimal.
    """
    if depth == 0 or state.is_terminal():
        return evaluate(state)
    succs = successors(state)
    if not succs:
        return evaluate(state)
    if maximizing:
        return max(expectimax(s, depth - 1, False, successors, evaluate) for s in succs)
    else:
        return float(sum(expectimax(s, depth - 1, True, successors, evaluate) for s in succs) / len(succs))


# ----------------------------------------------------------------------
# 3. Campus Grid Pursuit-Evasion Game State
# ----------------------------------------------------------------------
class PursuitEvasionState:
    """
    Two-player zero-sum Pursuit-Evasion state on a campus grid map:
      - Maximizer (Delivery Robot / Evader): Starts at `robot_pos`, wants to reach `goal_pos`
        while avoiding interception (`robot_pos == adv_pos`).
      - Minimizer (Adversarial Blocker / Pursuer): Starts at `adv_pos`, wants to intercept the
        delivery robot or block its corridor to `goal_pos`.
    """

    MOVES = [
        ("U", (-1, 0)),
        ("D", (1, 0)),
        ("L", (0, -1)),
        ("R", (0, 1)),
        ("STAY", (0, 0)),
    ]

    def __init__(
        self,
        grid: np.ndarray,
        robot_pos: Tuple[int, int],
        adv_pos: Tuple[int, int],
        goal_pos: Tuple[int, int],
        turn: str = "robot",
        step_count: int = 0,
        max_steps: int = 40,
        last_action: Optional[str] = None,
    ):
        self.grid = grid
        self.robot_pos = robot_pos
        self.adv_pos = adv_pos
        self.goal_pos = goal_pos
        self.turn = turn  # "robot" (Maximizer) or "adversary" (Minimizer)
        self.step_count = step_count
        self.max_steps = max_steps
        self.last_action = last_action

    def is_terminal(self) -> bool:
        if self.robot_pos == self.adv_pos:
            return True  # Intercepted!
        if self.robot_pos == self.goal_pos:
            return True  # Delivery completed!
        if self.step_count >= self.max_steps:
            return True  # Timeout
        return False

    def get_valid_neighbors(self, pos: Tuple[int, int], allow_stay: bool = False) -> List[Tuple[str, Tuple[int, int]]]:
        rows, cols = self.grid.shape
        valid = []
        for name, (dr, dc) in self.MOVES:
            if name == "STAY" and not allow_stay:
                continue
            nr, nc = pos[0] + dr, pos[1] + dc
            if 0 <= nr < rows and 0 <= nc < cols and self.grid[nr, nc] == 0:
                valid.append((name, (nr, nc)))
        if not valid:
            valid.append(("STAY", pos))
        return valid


def pursuit_successors(state: PursuitEvasionState) -> List[PursuitEvasionState]:
    """Generates successor game states for the active player."""
    succs = []
    if state.turn == "robot":
        for act_name, next_pos in state.get_valid_neighbors(state.robot_pos, allow_stay=False):
            succs.append(
                PursuitEvasionState(
                    grid=state.grid,
                    robot_pos=next_pos,
                    adv_pos=state.adv_pos,
                    goal_pos=state.goal_pos,
                    turn="adversary",
                    step_count=state.step_count + 1,
                    max_steps=state.max_steps,
                    last_action=act_name,
                )
            )
    else:
        for act_name, next_pos in state.get_valid_neighbors(state.adv_pos, allow_stay=True):
            # Goal cell is a protected campus delivery dock; adversary can block corridors but cannot camp inside dock
            if next_pos == state.goal_pos:
                continue
            succs.append(
                PursuitEvasionState(
                    grid=state.grid,
                    robot_pos=state.robot_pos,
                    adv_pos=next_pos,
                    goal_pos=state.goal_pos,
                    turn="robot",
                    step_count=state.step_count + 1,
                    max_steps=state.max_steps,
                    last_action=act_name,
                )
            )
    return succs


def evaluate_pursuit_state(state: PursuitEvasionState) -> float:
    """
    Heuristic evaluation function U(s) from the Delivery Robot's (Maximizer's) perspective:
      - Terminal Delivery Reached: +1000.0 - step_count
      - Terminal Intercepted by Adversary: -1000.0 + step_count
      - Non-terminal heuristic:
          - Rewards Robot for minimizing Manhattan distance to goal_pos (-35 * d_goal)
          - Models Adversary as a Corridor Patroller attempting to intercept the robot in the
            central campus quadrangle while the robot flanks around the central barrier.
    """
    if state.robot_pos == state.goal_pos and state.robot_pos != state.adv_pos:
        return 1000.0 - state.step_count
    if state.robot_pos == state.adv_pos:
        return -1000.0 + state.step_count

    d_goal = abs(state.robot_pos[0] - state.goal_pos[0]) + abs(state.robot_pos[1] - state.goal_pos[1])
    d_adv = abs(state.robot_pos[0] - state.adv_pos[0]) + abs(state.robot_pos[1] - state.adv_pos[1])

    # Immediate collision avoidance when adjacent to adversary
    safety_penalty = -500.0 if d_adv == 1 else (-35.0 if d_adv == 2 else 0.0)

    # Flank bonus: rewards routing around the open upper-right corridor when adversary patrols lower-left
    flank_bonus = 3.0 * (state.robot_pos[1] - state.robot_pos[0])

    return -35.0 * d_goal + 1.5 * d_adv + flank_bonus + safety_penalty


# ----------------------------------------------------------------------
# 4. Action Selection & Multi-Step Simulation Engine
# ----------------------------------------------------------------------
def choose_best_action(
    state: PursuitEvasionState,
    depth: int = 4,
    use_alphabeta: bool = True,
) -> Tuple[str, PursuitEvasionState, float, Dict[str, int]]:
    """
    Selects the optimal action for the current player (`state.turn`) using
    Minimax or Alpha-Beta pruning at lookahead depth `depth`.
    """
    maximizing = state.turn == "robot"
    succs = pursuit_successors(state)
    best_state = succs[0]
    stats = {"nodes": 0, "cutoffs": 0}

    if maximizing:
        best_val = float("-inf")
        alpha, beta = float("-inf"), float("inf")
        for s in succs:
            if use_alphabeta:
                val = alphabeta(s, depth - 1, alpha, beta, False, pursuit_successors, evaluate_pursuit_state, stats)
                alpha = max(alpha, val)
            else:
                val = _instrumented_minimax(s, depth - 1, False, pursuit_successors, evaluate_pursuit_state, stats)
            if val > best_val:
                best_val = val
                best_state = s
    else:
        best_val = float("inf")
        alpha, beta = float("-inf"), float("inf")
        for s in succs:
            if use_alphabeta:
                val = alphabeta(s, depth - 1, alpha, beta, True, pursuit_successors, evaluate_pursuit_state, stats)
                beta = min(beta, val)
            else:
                val = _instrumented_minimax(s, depth - 1, True, pursuit_successors, evaluate_pursuit_state, stats)
            if val < best_val:
                best_val = val
                best_state = s

    return best_state.last_action, best_state, best_val, stats


def _instrumented_minimax(
    state: Any,
    depth: int,
    maximizing: bool,
    successors: Callable[[Any], List[Any]],
    evaluate: Callable[[Any], float],
    stats: Dict[str, int],
) -> float:
    stats["nodes"] = stats.get("nodes", 0) + 1
    if depth == 0 or state.is_terminal():
        return evaluate(state)
    succs = successors(state)
    if not succs:
        return evaluate(state)
    if maximizing:
        return max(_instrumented_minimax(s, depth - 1, False, successors, evaluate, stats) for s in succs)
    else:
        return min(_instrumented_minimax(s, depth - 1, True, successors, evaluate, stats) for s in succs)


def simulate_pursuit_evasion(
    grid: np.ndarray,
    robot_start: Tuple[int, int] = (0, 0),
    adv_start: Tuple[int, int] = (5, 3),
    goal_pos: Optional[Tuple[int, int]] = None,
    depth: int = 4,
    max_rounds: int = 32,
) -> Dict[str, Any]:
    """
    Simulates a complete pursuit-evasion encounter on the campus grid where the
    Delivery Robot (Maximizer) uses depth-d Minimax/Alpha-Beta to evade an
    Adversarial Interceptor (Minimizer) placed near the central corridor and reach `goal_pos`.
    """
    rows, cols = grid.shape
    if goal_pos is None:
        goal_pos = (rows - 1, cols - 1)

    state = PursuitEvasionState(
        grid=grid,
        robot_pos=robot_start,
        adv_pos=adv_start,
        goal_pos=goal_pos,
        turn="robot",
        step_count=0,
        max_steps=max_rounds * 2,
    )

    robot_path = [robot_start]
    adv_path = [adv_start]
    step_logs = []

    while not state.is_terminal():
        turn_owner = state.turn
        action, next_state, val, stats = choose_best_action(state, depth=depth, use_alphabeta=True)
        state = next_state

        if turn_owner == "robot":
            robot_path.append(state.robot_pos)
        else:
            adv_path.append(state.adv_pos)

        dist = abs(state.robot_pos[0] - state.adv_pos[0]) + abs(state.robot_pos[1] - state.adv_pos[1])
        step_logs.append({
            "ply": state.step_count,
            "player": turn_owner,
            "action": action,
            "robot_pos": list(state.robot_pos),
            "adv_pos": list(state.adv_pos),
            "separation_manhattan": dist,
            "minimax_value": round(val, 2),
            "nodes_evaluated": stats["nodes"],
            "alpha_beta_cutoffs": stats["cutoffs"],
        })

    outcome = "GOAL_REACHED" if state.robot_pos == goal_pos else (
        "INTERCEPTED" if state.robot_pos == state.adv_pos else "TIMEOUT"
    )

    return {
        "outcome": outcome,
        "total_plies": state.step_count,
        "robot_moves": len(robot_path) - 1,
        "min_separation": min([log["separation_manhattan"] for log in step_logs], default=0),
        "robot_path": [list(p) for p in robot_path],
        "adv_path": [list(p) for p in adv_path],
        "goal_pos": list(goal_pos),
        "step_logs": step_logs,
    }


def benchmark_minimax_vs_alphabeta(grid: np.ndarray, max_depth: int = 5) -> List[Dict[str, Any]]:
    """
    Compares standard Minimax vs. Alpha-Beta Pruning across search depths 1..max_depth
    to verify identical minimax values and quantify node pruning efficiency.
    """
    state = PursuitEvasionState(
        grid=grid,
        robot_pos=(3, 3),
        adv_pos=(5, 4),
        goal_pos=(grid.shape[0] - 1, grid.shape[1] - 1),
        turn="robot",
    )

    results = []
    for d in range(1, max_depth + 1):
        _, _, mm_val, mm_stats = choose_best_action(state, depth=d, use_alphabeta=False)
        _, _, ab_val, ab_stats = choose_best_action(state, depth=d, use_alphabeta=True)
        reduction_pct = (1.0 - (ab_stats["nodes"] / max(mm_stats["nodes"], 1))) * 100.0
        results.append({
            "depth": d,
            "minimax_value": round(mm_val, 2),
            "alphabeta_value": round(ab_val, 2),
            "values_match": abs(mm_val - ab_val) < 1e-6,
            "minimax_nodes": mm_stats["nodes"],
            "alphabeta_nodes": ab_stats["nodes"],
            "cutoffs": ab_stats["cutoffs"],
            "node_reduction_pct": round(reduction_pct, 2),
        })
    return results
