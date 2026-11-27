"""
run_part4.py - Master Integration Pipeline for Part 4: Probabilistic Reasoning, RL & Adversarial Search
Executes:
  1. Starter verification baseline (Bayesian query P(Obstacle|Wet=1) & 2-state Q-Learning sanity check).
  2. Empirical & Multi-Sensor Bayesian Network Fusion from data/bayes/sensor_readings.csv.
  3. Stochastic Campus Grid Delivery Reinforcement Learning (Q-Learning, SARSA, Double Q-Learning) vs.
     Model-Based Exact Value Iteration across Small (12x12) and Medium (18x18) campus maps, coupled with
     NLP requests from data/nlp/requests.csv.
  4. Game-Theoretic Minimax & Alpha-Beta Pruning Pursuit-Evasion Simulation and Depth Benchmark.
  5. Automated serialization of deliverables to src/part4_uncertainty_rl/part4_results.json.
"""

import os
import csv
import json
import numpy as np

from bayes_net import BayesianNetwork
from mdp_rl import (
    QLearningAgent,
    CampusGridMDP,
    value_iteration,
    train_rl_agent,
)
from adversarial import (
    minimax,
    PursuitEvasionState,
    pursuit_successors,
    evaluate_pursuit_state,
    simulate_pursuit_evasion,
    benchmark_minimax_vs_alphabeta,
)


def resolve_path(script_dir: str, candidates: list) -> str:
    for rel in candidates:
        p = os.path.join(script_dir, rel)
        if os.path.exists(p):
            return p
        if os.path.exists(rel):
            return os.path.abspath(rel)
    raise FileNotFoundError(f"Could not locate any of: {candidates}")


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))

    print("=" * 88)
    print("PART 4: PROBABILISTIC REASONING, REINFORCEMENT LEARNING & ADVERSARIAL SEARCH")
    print("=" * 88)

    # ------------------------------------------------------------------
    # STAGE 0: Starter Baseline Verification
    # ------------------------------------------------------------------
    print("\n[STAGE 0] Starter Baseline Sanity Check")
    print("-" * 88)
    bn = BayesianNetwork({})
    p_obs_wet1 = bn.query("obs", {"wet": 1})
    print("P(Obstacle|Wet=1):", p_obs_wet1)

    starter_agent = QLearningAgent()
    states = ["A", "B"]
    actions = ["L", "R"]
    for ep in range(100):
        s = "A"
        a = starter_agent.choose(s, actions)
        reward = 1 if a == "R" else 0
        starter_agent.update(s, a, reward, "B", actions)
    print("Learned Q (2-state baseline):", starter_agent.Q)

    # ------------------------------------------------------------------
    # STAGE 1: Bayesian Network Sensor Fusion & Dataset Analysis
    # ------------------------------------------------------------------
    print("\n[STAGE 1] Bayesian Network Sensor Fusion (data/bayes/sensor_readings.csv)")
    print("-" * 88)
    sensor_csv = resolve_path(script_dir, ["data/bayes/sensor_readings.csv", "sensor_readings.csv"])
    bn_empirical = BayesianNetwork.from_csv(sensor_csv, laplace_alpha=1.0, blend_weight=0.0)

    emp = bn_empirical.empirical_summary
    print(f"Loaded {emp['num_records']} empirical sensor logs from: {sensor_csv}")
    print(f"Empirical MLE Counts : {emp['counts']}")
    print(f"Empirical MLE Probs  : {emp['mle_estimates']}")
    print(f"Laplace Smoothed CPTs: {emp['laplace_smoothed']}\n")

    scenario_battery = bn.evaluate_scenario_battery()
    print(f"{'Sensor Evidence Scenario':<46} | {'P(Obs=0|E)':<10} | {'P(Obs=1|E)':<10} | {'P(Rain=1|E)':<10}")
    print("-" * 88)
    for row in scenario_battery:
        print(
            f"{row['scenario']:<46} | {row['P(Obs=0|E)']:<10.4f} | "
            f"{row['P(Obs=1|E)']:<10.4f} | {row['P(Rain=1|E)']:<10.4f}"
        )

    # Extract posterior obstacle probability under wet sensor reading to parameterize the RL MDP
    bn_hazard_wet1 = p_obs_wet1[1]  # 0.3081

    # ------------------------------------------------------------------
    # STAGE 2: Stochastic Delivery MDP & Reinforcement Learning vs. Planning
    # ------------------------------------------------------------------
    print("\n[STAGE 2] Stochastic Delivery RL (Q-Learning, SARSA, Double-Q) vs. Exact Value Iteration")
    print("-" * 88)
    small_map_csv = resolve_path(script_dir, ["data/maps/campus_map_small.csv", "campus_map_small.csv"])
    medium_map_csv = resolve_path(script_dir, ["data/maps/campus_map_medium.csv", "campus_map_medium.csv"])
    requests_csv = resolve_path(script_dir, ["data/nlp/requests.csv", "requests.csv"])

    # Load delivery requests to link Part 3 NLP mission intents with Part 4 stochastic execution
    mission_requests = []
    with open(requests_csv, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            mission_requests.append(r)
    print(f"Loaded {len(mission_requests)} campus mission requests from {os.path.basename(requests_csv)}:")
    for idx, req in enumerate(mission_requests, 1):
        print(f"  Mission #{idx} [{req['intent'].upper()}]: \"{req['utterance']}\"")

    # Configure Small Campus Map (12x12) Stochastic Delivery MDP
    # Slip probability modulated by Bayesian posterior under wet sensor conditions
    mdp_small = CampusGridMDP.from_csv(
        small_map_csv,
        start=(0, 0),
        goal=(11, 11),
        slip_prob=0.15,
        bn_hazard_prob=bn_hazard_wet1,
    )

    # 2A. Exact Model-Based Value Iteration
    vi_V_small, vi_policy_small, vi_deltas_small = value_iteration(mdp_small, gamma=0.95)
    print(
        f"\n[Small Campus Map 12x12] Value Iteration converged in {len(vi_deltas_small)} iterations "
        f"(V*(start) = {vi_V_small[mdp_small.start]:.2f})"
    )

    # 2B. Train Model-Free RL Agents on Small Map (12x12)
    rl_q_small = train_rl_agent(mdp_small, algorithm="q_learning", episodes=500, seed=42)
    rl_sarsa_small = train_rl_agent(mdp_small, algorithm="sarsa", episodes=500, seed=42)
    rl_doubleq_small = train_rl_agent(mdp_small, algorithm="double_q", episodes=500, seed=42)

    print(f"\n{'Algorithm (12x12 Small Map)':<32} | {'Avg Reward (Last 50)':<20} | {'Avg Steps':<12} | {'Success Rate'}")
    print("-" * 88)
    for label, res in [
        ("Tabular Q-Learning (Off-Policy)", rl_q_small),
        ("SARSA (On-Policy Safe Explore)", rl_sarsa_small),
        ("Double Q-Learning (Unbiased)", rl_doubleq_small),
    ]:
        print(
            f"{label:<32} | {res['final_50_avg_reward']:<20.2f} | "
            f"{res['final_50_avg_steps']:<12.2f} | {res['final_50_success_rate']:.1f}%"
        )

    # 2C. Train on Medium Campus Map (18x18)
    mdp_medium = CampusGridMDP.from_csv(
        medium_map_csv,
        start=(0, 0),
        goal=(17, 17),
        slip_prob=0.15,
        bn_hazard_prob=bn_hazard_wet1,
    )
    vi_V_med, vi_policy_med, vi_deltas_med = value_iteration(mdp_medium, gamma=0.95)
    rl_q_med = train_rl_agent(mdp_medium, algorithm="q_learning", episodes=700, max_steps=300, seed=42)
    print(
        f"\n[Medium Campus Map 18x18] Value Iteration converged in {len(vi_deltas_med)} iters "
        f"(V*(start) = {vi_V_med[mdp_medium.start]:.2f}) | "
        f"Q-Learning Last-50 Avg Reward = {rl_q_med['final_50_avg_reward']:.2f}, "
        f"Success Rate = {rl_q_med['final_50_success_rate']:.1f}%"
    )

    # ------------------------------------------------------------------
    # STAGE 3: Adversarial Minimax & Alpha-Beta Pursuit-Evasion
    # ------------------------------------------------------------------
    print("\n[STAGE 3] Adversarial Minimax & Alpha-Beta Pursuit-Evasion Demo")
    print("-" * 88)
    pe_sim = simulate_pursuit_evasion(
        grid=mdp_small.grid,
        robot_start=(0, 0),
        adv_start=(8, 3),
        goal_pos=(11, 11),
        depth=4,
        max_rounds=32,
    )
    print(
        f"Pursuit-Evasion Outcome : {pe_sim['outcome']} in {pe_sim['total_plies']} plies "
        f"({pe_sim['robot_moves']} robot moves, Min Manhattan Separation = {pe_sim['min_separation']})"
    )
    print(f"Robot Evasion Trajectory: {pe_sim['robot_path']}")
    print(f"Adversary Pursuit Path  : {pe_sim['adv_path']}\n")

    ab_bench = benchmark_minimax_vs_alphabeta(mdp_small.grid, max_depth=5)
    print(f"{'Depth':<7} | {'Minimax Val':<12} | {'AlphaBeta Val':<14} | {'Minimax Nodes':<14} | {'AlphaBeta Nodes':<16} | {'Pruning %'}")
    print("-" * 88)
    for row in ab_bench:
        print(
            f"d = {row['depth']:<3} | {row['minimax_value']:<12.2f} | {row['alphabeta_value']:<14.2f} | "
            f"{row['minimax_nodes']:<14} | {row['alphabeta_nodes']:<16} | {row['node_reduction_pct']:.2f}%"
        )

    # ------------------------------------------------------------------
    # STAGE 4: Save Comprehensive Deliverable JSON
    # ------------------------------------------------------------------
    results_payload = {
        "starter_baseline": {
            "P_Obstacle_given_Wet1": {str(k): round(v, 6) for k, v in p_obs_wet1.items()},
            "two_state_Q": {f"{k[0]}_{k[1]}": round(v, 4) for k, v in starter_agent.Q.items()},
        },
        "bayesian_network": {
            "empirical_summary": emp,
            "joint_distribution": bn.joint_distribution_table(),
            "scenario_battery": scenario_battery,
        },
        "reinforcement_learning": {
            "missions": mission_requests,
            "small_map_12x12": {
                "value_iteration_iters": len(vi_deltas_small),
                "value_iteration_v_start": round(vi_V_small[mdp_small.start], 4),
                "q_learning": {
                    "final_50_avg_reward": round(rl_q_small["final_50_avg_reward"], 4),
                    "final_50_avg_steps": round(rl_q_small["final_50_avg_steps"], 4),
                    "final_50_success_rate": round(rl_q_small["final_50_success_rate"], 2),
                    "greedy_trajectory": [list(p) for p in rl_q_small["greedy_trajectory"]],
                    "episode_rewards": [round(x, 3) for x in rl_q_small["episode_rewards"]],
                    "episode_steps": rl_q_small["episode_steps"],
                },
                "sarsa": {
                    "final_50_avg_reward": round(rl_sarsa_small["final_50_avg_reward"], 4),
                    "final_50_avg_steps": round(rl_sarsa_small["final_50_avg_steps"], 4),
                    "final_50_success_rate": round(rl_sarsa_small["final_50_success_rate"], 2),
                    "greedy_trajectory": [list(p) for p in rl_sarsa_small["greedy_trajectory"]],
                    "episode_rewards": [round(x, 3) for x in rl_sarsa_small["episode_rewards"]],
                    "episode_steps": rl_sarsa_small["episode_steps"],
                },
                "double_q": {
                    "final_50_avg_reward": round(rl_doubleq_small["final_50_avg_reward"], 4),
                    "final_50_avg_steps": round(rl_doubleq_small["final_50_avg_steps"], 4),
                    "final_50_success_rate": round(rl_doubleq_small["final_50_success_rate"], 2),
                    "greedy_trajectory": [list(p) for p in rl_doubleq_small["greedy_trajectory"]],
                    "episode_rewards": [round(x, 3) for x in rl_doubleq_small["episode_rewards"]],
                    "episode_steps": rl_doubleq_small["episode_steps"],
                },
            },
            "medium_map_18x18": {
                "value_iteration_iters": len(vi_deltas_med),
                "value_iteration_v_start": round(vi_V_med[mdp_medium.start], 4),
                "q_learning": {
                    "final_50_avg_reward": round(rl_q_med["final_50_avg_reward"], 4),
                    "final_50_avg_steps": round(rl_q_med["final_50_avg_steps"], 4),
                    "final_50_success_rate": round(rl_q_med["final_50_success_rate"], 2),
                    "greedy_trajectory": [list(p) for p in rl_q_med["greedy_trajectory"]],
                },
            },
        },
        "adversarial_search": {
            "pursuit_evasion_simulation": pe_sim,
            "minimax_vs_alphabeta_benchmark": ab_bench,
        },
    }

    out_paths = [
        os.path.join(script_dir, "src", "part4_uncertainty_rl", "part4_results.json"),
        os.path.join(script_dir, "part4_results.json"),
    ]
    for p in out_paths:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(results_payload, f, indent=2)

    print("=" * 88)
    print(f"Saved complete Part 4 deliverable logs to: {out_paths[0]}")
    print("=" * 88)


if __name__ == "__main__":
    main()
