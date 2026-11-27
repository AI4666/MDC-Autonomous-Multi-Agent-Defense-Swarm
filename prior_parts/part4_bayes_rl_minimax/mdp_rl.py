"""
mdp_rl.py - Reinforcement Learning (Q-Learning, SARSA, Double Q-Learning) & Exact MDP Value Iteration
For Stochastic Campus Delivery Navigation under Bayesian Sensor Uncertainty.
"""

import os
import csv
import random
from typing import Dict, List, Tuple, Optional, Any
import numpy as np


# ----------------------------------------------------------------------
# 1. Starter-Compatible Tabular Q-Learning Agent
# ----------------------------------------------------------------------
class QLearningAgent:
    """
    Model-free Temporal-Difference Q-Learning Agent:
        Q(s, a) <- Q(s, a) + alpha * [r + gamma * max_{a'} Q(s', a') - Q(s, a)]
    """

    def __init__(self, alpha: float = 0.5, gamma: float = 0.95, epsilon: float = 0.1):
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.Q: Dict[Tuple[Any, Any], float] = {}

    def getQ(self, state: Any, action: Any) -> float:
        return self.Q.get((state, action), 0.0)

    def choose(self, state: Any, actions: List[Any], greedy: bool = False) -> Any:
        if not greedy and random.random() < self.epsilon:
            return random.choice(actions)
        qs = [self.getQ(state, a) for a in actions]
        max_q = max(qs)
        # Random tie-breaking among best actions prevents directional stagnation
        best_indices = [i for i, q in enumerate(qs) if abs(q - max_q) < 1e-9]
        return actions[random.choice(best_indices)]

    def update(self, state: Any, action: Any, reward: float, next_state: Any, actions: List[Any], done: bool = False) -> float:
        maxQ = 0.0 if done else max([self.getQ(next_state, a) for a in actions], default=0.0)
        old = self.getQ(state, action)
        td_error = reward + self.gamma * maxQ - old
        self.Q[(state, action)] = old + self.alpha * td_error
        return td_error

    def extract_policy(self, states: List[Any], actions: List[Any]) -> Dict[Any, Any]:
        policy = {}
        for s in states:
            qs = [self.getQ(s, a) for a in actions]
            policy[s] = actions[int(np.argmax(qs))]
        return policy


# ----------------------------------------------------------------------
# 2. On-Policy SARSA Agent (Safe Exploration Comparison)
# ----------------------------------------------------------------------
class SARSAAgent(QLearningAgent):
    """
    On-policy Temporal-Difference SARSA Agent:
        Q(s, a) <- Q(s, a) + alpha * [r + gamma * Q(s', a') - Q(s, a)]
    Evaluated against off-policy Q-Learning near high-penalty obstacle walls.
    """

    def update_sarsa(
        self,
        state: Any,
        action: Any,
        reward: float,
        next_state: Any,
        next_action: Any,
        done: bool = False,
    ) -> float:
        next_q = 0.0 if done else self.getQ(next_state, next_action)
        old = self.getQ(state, action)
        td_error = reward + self.gamma * next_q - old
        self.Q[(state, action)] = old + self.alpha * td_error
        return td_error


# ----------------------------------------------------------------------
# 3. Double Q-Learning Agent (AI Enhancement: Maximization Bias Mitigation)
# ----------------------------------------------------------------------
class DoubleQLearningAgent:
    """
    Double Q-Learning (Hasselt, 2010) decoupling action selection and evaluation
    across two independent estimators QA and QB to eliminate positive maximization bias
    in stochastic environments.
    """

    def __init__(self, alpha: float = 0.5, gamma: float = 0.95, epsilon: float = 0.1):
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.QA: Dict[Tuple[Any, Any], float] = {}
        self.QB: Dict[Tuple[Any, Any], float] = {}

    def getQ(self, state: Any, action: Any) -> float:
        return 0.5 * (self.QA.get((state, action), 0.0) + self.QB.get((state, action), 0.0))

    def choose(self, state: Any, actions: List[Any], greedy: bool = False) -> Any:
        if not greedy and random.random() < self.epsilon:
            return random.choice(actions)
        qs = [self.getQ(state, a) for a in actions]
        max_q = max(qs)
        best_indices = [i for i, q in enumerate(qs) if abs(q - max_q) < 1e-9]
        return actions[random.choice(best_indices)]

    def update(self, state: Any, action: Any, reward: float, next_state: Any, actions: List[Any], done: bool = False) -> float:
        if random.random() < 0.5:
            # Update QA using QB for value evaluation
            if done:
                target_next = 0.0
            else:
                best_a = max(actions, key=lambda a: self.QA.get((next_state, a), 0.0))
                target_next = self.QB.get((next_state, best_a), 0.0)
            old = self.QA.get((state, action), 0.0)
            td_error = reward + self.gamma * target_next - old
            self.QA[(state, action)] = old + self.alpha * td_error
        else:
            # Update QB using QA for value evaluation
            if done:
                target_next = 0.0
            else:
                best_a = max(actions, key=lambda a: self.QB.get((next_state, a), 0.0))
                target_next = self.QA.get((next_state, best_a), 0.0)
            old = self.QB.get((state, action), 0.0)
            td_error = reward + self.gamma * target_next - old
            self.QB[(state, action)] = old + self.alpha * td_error
        return td_error


# ----------------------------------------------------------------------
# 4. Stochastic Campus Delivery Grid MDP Environment
# ----------------------------------------------------------------------
class CampusGridMDP:
    """
    Stochastic Campus Grid Delivery Environment loaded from campus_map_small.csv or campus_map_medium.csv.
    
    Transition Dynamics:
      - With probability (1 - slip_prob), the robot moves in the intended cardinal direction.
      - With probability (slip_prob / 2), the robot slips 90 degrees left of intended direction.
      - With probability (slip_prob / 2), the robot slips 90 degrees right of intended direction.
      - Notice how `slip_prob` can be modulated directly by the Bayesian Network posterior P(Obstacle/Wet | Evidence)!

    Rewards:
      - Reaching goal state: +100.0
      - Hitting a static obstacle or boundary wall: -15.0 (robot bounces back to current cell)
      - Entering a wet/rain hazard zone adjacent to central barrier: -4.0 * bn_hazard_prob
      - Standard step cost: -1.0
    """

    ACTIONS = ["U", "D", "L", "R"]
    ACTION_DELTAS = {
        "U": (-1, 0),
        "D": (1, 0),
        "L": (0, -1),
        "R": (0, 1),
    }
    PERPENDICULAR = {
        "U": ["L", "R"],
        "D": ["R", "L"],
        "L": ["D", "U"],
        "R": ["U", "D"],
    }

    def __init__(
        self,
        grid: np.ndarray,
        start: Tuple[int, int] = (0, 0),
        goal: Optional[Tuple[int, int]] = None,
        slip_prob: float = 0.15,
        bn_hazard_prob: float = 0.308,
    ):
        self.grid = np.array(grid, dtype=int)
        self.rows, self.cols = self.grid.shape
        self.start = start
        self.goal = goal if goal is not None else (self.rows - 1, self.cols - 1)
        self.slip_prob = slip_prob
        self.bn_hazard_prob = bn_hazard_prob

        # Define high-exposure rain/puddle zones near central barrier cells
        self.hazard_cells = self._compute_hazard_zones()

    @classmethod
    def from_csv(
        cls,
        csv_path: str,
        start: Tuple[int, int] = (0, 0),
        goal: Optional[Tuple[int, int]] = None,
        slip_prob: float = 0.15,
        bn_hazard_prob: float = 0.308,
    ) -> "CampusGridMDP":
        grid = []
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                if row:
                    grid.append([int(x.strip()) for x in row if x.strip() != ""])
        return cls(np.array(grid, dtype=int), start=start, goal=goal, slip_prob=slip_prob, bn_hazard_prob=bn_hazard_prob)

    def _compute_hazard_zones(self) -> set:
        """Cells immediately adjacent to static obstacles experience pooling water & congestion risk."""
        hazards = set()
        obs_rows, obs_cols = np.where(self.grid == 1)
        for r, c in zip(obs_rows, obs_cols):
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                nr, nc = int(r + dr), int(c + dc)
                if 0 <= nr < self.rows and 0 <= nc < self.cols and self.grid[nr, nc] == 0:
                    if (nr, nc) != self.start and (nr, nc) != self.goal:
                        hazards.add((nr, nc))
        return hazards

    def get_all_states(self) -> List[Tuple[int, int]]:
        states = []
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r, c] == 0:
                    states.append((r, c))
        return states

    def get_transitions(self, state: Tuple[int, int], action: str) -> List[Tuple[float, Tuple[int, int], float, bool]]:
        """
        Returns exact MDP transition distribution [(prob, next_state, reward, done), ...]
        for model-based Value Iteration comparison.
        """
        if state == self.goal:
            return [(1.0, state, 0.0, True)]

        outcomes = [
            (1.0 - self.slip_prob, action),
            (self.slip_prob / 2.0, self.PERPENDICULAR[action][0]),
            (self.slip_prob / 2.0, self.PERPENDICULAR[action][1]),
        ]

        transitions = []
        for prob, actual_act in outcomes:
            if prob <= 0.0:
                continue
            dr, dc = self.ACTION_DELTAS[actual_act]
            nr, nc = state[0] + dr, state[1] + dc

            # Check boundary or obstacle collision
            if not (0 <= nr < self.rows and 0 <= nc < self.cols) or self.grid[nr, nc] == 1:
                next_s = state
                reward = -12.0  # Collision penalty
                done = False
            elif (nr, nc) == self.goal:
                next_s = (nr, nc)
                reward = 100.0
                done = True
            else:
                next_s = (nr, nc)
                hazard_penalty = -4.5 * self.bn_hazard_prob if next_s in self.hazard_cells else 0.0
                reward = -1.0 + hazard_penalty
                done = False

            transitions.append((prob, next_s, reward, done))
        return transitions

    def step(self, state: Tuple[int, int], action: str) -> Tuple[Tuple[int, int], float, bool]:
        """Stochastic environment step for model-free RL agents."""
        transitions = self.get_transitions(state, action)
        probs = [t[0] for t in transitions]
        idx = np.random.choice(len(transitions), p=probs)
        _, next_s, reward, done = transitions[idx]
        return next_s, reward, done


# ----------------------------------------------------------------------
# 5. Model-Based Exact Value Iteration (Planning vs. Learning Benchmark)
# ----------------------------------------------------------------------
def value_iteration(
    mdp: CampusGridMDP,
    gamma: float = 0.95,
    theta: float = 1e-6,
    max_iterations: int = 500,
) -> Tuple[Dict[Tuple[int, int], float], Dict[Tuple[int, int], str], List[float]]:
    """
    Solves the stochastic CampusGridMDP exactly via Bellman optimality updates:
        V_{k+1}(s) = max_a sum_{s', r} P(s', r | s, a) [r + gamma * V_k(s')]
    Returns (V, policy, delta_history).
    """
    states = mdp.get_all_states()
    V = {s: 0.0 for s in states}
    policy = {s: "R" for s in states}
    delta_history = []

    for _ in range(max_iterations):
        delta = 0.0
        for s in states:
            if s == mdp.goal:
                V[s] = 0.0
                continue
            q_vals = {}
            for a in mdp.ACTIONS:
                q_vals[a] = sum(
                    prob * (reward + gamma * (0.0 if done else V[next_s]))
                    for prob, next_s, reward, done in mdp.get_transitions(s, a)
                )
            best_a = max(q_vals, key=q_vals.get)
            best_v = q_vals[best_a]
            delta = max(delta, abs(best_v - V[s]))
            V[s] = best_v
            policy[s] = best_a
        delta_history.append(delta)
        if delta < theta:
            break

    return V, policy, delta_history


# ----------------------------------------------------------------------
# 6. Training & Evaluation Harness for RL Agents
# ----------------------------------------------------------------------
def train_rl_agent(
    mdp: CampusGridMDP,
    algorithm: str = "q_learning",
    episodes: int = 450,
    max_steps: int = 200,
    alpha: float = 0.35,
    gamma: float = 0.95,
    epsilon_start: float = 0.35,
    epsilon_end: float = 0.02,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Trains Q-Learning, SARSA, or Double Q-Learning on the stochastic CampusGridMDP
    with exponential epsilon decay and logs per-episode reward, step count, and success rate.
    """
    random.seed(seed)
    np.random.seed(seed)

    if algorithm == "sarsa":
        agent = SARSAAgent(alpha=alpha, gamma=gamma, epsilon=epsilon_start)
    elif algorithm == "double_q":
        agent = DoubleQLearningAgent(alpha=alpha, gamma=gamma, epsilon=epsilon_start)
    else:
        agent = QLearningAgent(alpha=alpha, gamma=gamma, epsilon=epsilon_start)

    decay_rate = (epsilon_end / max(epsilon_start, 1e-6)) ** (1.0 / max(episodes, 1))

    episode_rewards = []
    episode_steps = []
    episode_success = []

    for ep in range(episodes):
        s = mdp.start
        total_reward = 0.0
        reached_goal = False

        if algorithm == "sarsa":
            a = agent.choose(s, mdp.ACTIONS)

        for step_idx in range(1, max_steps + 1):
            if algorithm != "sarsa":
                a = agent.choose(s, mdp.ACTIONS)

            next_s, reward, done = mdp.step(s, a)
            total_reward += reward

            if algorithm == "sarsa":
                next_a = agent.choose(next_s, mdp.ACTIONS)
                agent.update_sarsa(s, a, reward, next_s, next_a, done=done)
                s, a = next_s, next_a
            else:
                agent.update(s, a, reward, next_s, mdp.ACTIONS, done=done)
                s = next_s

            if done:
                reached_goal = True
                break

        agent.epsilon = max(epsilon_end, agent.epsilon * decay_rate)
        episode_rewards.append(total_reward)
        episode_steps.append(step_idx)
        episode_success.append(1 if reached_goal else 0)

    # Extract greedy trajectory and value map
    states = mdp.get_all_states()
    learned_V = {s: max([agent.getQ(s, a) for a in mdp.ACTIONS]) for s in states}
    learned_policy = {s: agent.choose(s, mdp.ACTIONS, greedy=True) for s in states}

    # Rollout deterministic greedy trajectory (slip_prob = 0 evaluation)
    traj = [mdp.start]
    curr = mdp.start
    visited = {curr}
    for _ in range(mdp.rows * mdp.cols):
        if curr == mdp.goal:
            break
        act = learned_policy.get(curr, "R")
        dr, dc = mdp.ACTION_DELTAS[act]
        nxt = (curr[0] + dr, curr[1] + dc)
        if not (0 <= nxt[0] < mdp.rows and 0 <= nxt[1] < mdp.cols) or mdp.grid[nxt[0], nxt[1]] == 1:
            break
        traj.append(nxt)
        if nxt in visited and nxt != mdp.goal:
            break
        visited.add(nxt)
        curr = nxt

    return {
        "algorithm": algorithm,
        "agent": agent,
        "episode_rewards": episode_rewards,
        "episode_steps": episode_steps,
        "episode_success": episode_success,
        "learned_V": learned_V,
        "learned_policy": learned_policy,
        "greedy_trajectory": traj,
        "final_50_avg_reward": float(np.mean(episode_rewards[-50:])),
        "final_50_avg_steps": float(np.mean(episode_steps[-50:])),
        "final_50_success_rate": float(np.mean(episode_success[-50:]) * 100.0),
    }
