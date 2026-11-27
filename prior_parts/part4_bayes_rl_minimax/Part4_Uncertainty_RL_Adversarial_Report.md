# Probabilistic Reasoning, Reinforcement Learning, and Adversarial Game-Theoretic Search for Autonomous Campus Delivery Robotics Under Uncertainty

**Course:** CAI4505C – Artificial Intelligence  
**Institution:** School of Engineering and Technology, Miami Dade College  
**Authors:** Jorge Mendoza, Miguel Martinez, Alexis Zisopulos, and Jaime Flórez  
**Date:** November 18, 2026 | **Milestone:** Project Part 4 – Probabilistic Reasoning, RL & Adversarial Search  

---

## Abstract
Autonomous mobile robots (AMRs) operating in outdoor campus environments must make reliable navigation decisions despite noisy perceptual sensors, weather-induced kinematic wheel slip, and dynamic adversarial agents blocking transit corridors. This report presents the design, mathematical formulation, and empirical evaluation of the Part 4 Decision-Under-Uncertainty Subsystem. First, we construct a Directed Acyclic Graph (DAG) Bayesian Network fusing meteorological priors (`Weather`), surface moisture detectors (`Wet Sensor`), wheel traction telemetry (`Slip`), and optical/LiDAR anomaly returns (`LiDAR`) to infer posterior obstacle probabilities via exact variable enumeration and Laplace-smoothed Maximum Likelihood Estimation from `data/bayes/sensor_readings.csv`. Second, we formulate stochastic campus delivery across the $12 \times 12$ Small and $18 \times 18$ Medium Campus Maps as a Markov Decision Process (MDP) with 15% perpendicular slip transitions and Bayesian hazard penalties, comparing model-based Bellman Value Iteration against model-free Tabular Q-Learning, on-policy SARSA, and unbiased Double Q-Learning. Third, we implement depth-limited Minimax and Alpha-Beta Pruning for a two-player zero-sum pursuit-evasion encounter, demonstrating a 100% delivery evasion rate with a 5-cell minimum safety margin and up to 81.51% search tree node pruning at depth $d=4$. Finally, we examine Deep Q-Network (DQN) and Distributional RL extensions for continuous robotic state spaces.

---

## 1. Introduction: Uncertainty, Sequential Decision-Making, and Adversarial Reasoning

Classical pathfinding algorithms such as $A^*$ and Greedy Best-First Search (developed in Part 1) and deterministic first-order rule engines (Part 3) rely on three strong assumptions: full observability of the environment, deterministic action outcomes, and benign static surroundings. In real-world campus robotics, all three assumptions are routinely violated. Subtropical rainstorms at Miami Dade College degrade optical cameras and wet-surface sensors, creating partial observability and sensor noise (Thrun, Burgard, & Fox, 2005). Furthermore, wet walkways induce stochastic wheel slip during locomotion, while congested pathways or malicious actors introduce adversarial obstructions that actively block delivery trajectories.

To achieve operational resilience, our Part 4 architecture unifies three foundational pillars of modern Artificial Intelligence:
1. **Probabilistic Graphical Models (Bayesian Networks):** Apply Bayes' rule over factored conditional probability tables (CPTs) to fuse noisy multi-modal sensor readings into coherent posterior belief distributions (Pearl, 1988).
2. **Reinforcement Learning (RL) within Markov Decision Processes (MDPs):** Enable an agent to learn optimal sequential policies through environmental interaction and Temporal-Difference (TD) bootstrapping without requiring an explicit transition model (Sutton & Barto, 2018).
3. **Game-Theoretic Adversarial Search (Minimax with Alpha-Beta Pruning):** Compute worst-case optimal evasion maneuvers against an intelligent pursuer in zero-sum pursuit-evasion encounters (Russell & Norvig, 2020).

---

## 2. Scenario Description: Sensor Fusion, Stochastic RL, and Adversarial Threats

### 2.1 Bayesian Network Sensor Fusion and Empirical Parameter Estimation
The campus robot traverses outdoor corridors connecting the Library, Science, and Engineering buildings (as specified in `data/nlp/requests.csv`). Environmental weather $W \in \{0=\text{Clear}, 1=\text{Rain}\}$ acts as a causal parent governing both pavement moisture detected by the chassis Wet Sensor $R \in \{0, 1\}$ and physical pathway Obstacles/Hazards $O \in \{0, 1\}$ (e.g., pooling water, fallen debris). In `bayes_net.py`, we implement exact inference by variable enumeration over the joint distribution:

$$P(W, R, O) = P(W) \cdot P(R \mid W) \cdot P(O \mid W)$$

We also extend the causal graph to 5 nodes by incorporating Wheel Slip telemetry $S$ (child of Wet Sensor $R$) and optical/LiDAR anomaly returns $L$ (common child of Obstacle $O$ and Weather $W$, capturing rain-scatter false alarms). Given the domain prior $P(W=1) = 0.30$, $P(R=1 \mid W=0) = 0.10$, $P(R=1 \mid W=1) = 0.85$, $P(O=1 \mid W=0) = 0.20$, and $P(O=1 \mid W=1) = 0.35$, observing a wet surface reading ($R=1$) shifts the posterior rain probability from $30.00\%$ to $78.46\%$ and elevates the posterior obstacle hazard $P(O=1 \mid R=1)$ from $24.50\%$ to $31.77\%$ (exact fraction: $0.10325 / 0.32500 = 0.317692$). When fused with a concurrent LiDAR reflection ($R=1, L=1$), the obstacle posterior surges to $67.83\%$, whereas a clear LiDAR scan in dry conditions ($R=0, L=0$) suppresses obstacle belief to $2.15\%$.

| Evidence Scenario ($E$) | Posterior $P(\text{Obs}=0 \mid E)$ | Posterior $P(\text{Obs}=1 \mid E)$ | Posterior $P(\text{Rain}=1 \mid E)$ | Operational Risk Action |
| :--- | :---: | :---: | :---: | :--- |
| **Prior (No Sensor Evidence, $E=\emptyset$)** | 0.7550 (75.50%) | 0.2450 (24.50%) | 0.3000 (30.00%) | Nominal cruise speed |
| **Wet Sensor = 0 (Dry Surface)** | 0.7900 (79.00%) | 0.2100 (21.00%) | 0.0667 (6.67%) | Fast deterministic routing |
| **Wet Sensor = 1 (Wet Surface, Starter Query)** | 0.6823 (68.23%) | **0.3177 (31.77%)** | 0.7846 (78.46%) | Activate 15% slip MDP & hazard buffer |
| **Multi-Sensor: Wet=0 + LiDAR=0 (Clear Scan)** | 0.9785 (97.85%) | 0.0215 (2.15%) | 0.0513 (5.13%) | High-confidence clear corridor |
| **Multi-Sensor: Wet=1 + LiDAR=0 (Rain, No Hit)** | 0.8991 (89.91%) | 0.1009 (10.09%) | 0.7337 (73.37%) | Moderate speed, wet traction mode |
| **Multi-Sensor: Wet=0 + LiDAR=1 (Dry, LiDAR Hit)** | 0.1948 (19.48%) | 0.8052 (80.52%) | 0.1153 (11.53%) | High-confidence obstacle avoidance |
| **Multi-Sensor: Wet=1 + LiDAR=1 (Rain + Hit)** | 0.3217 (32.17%) | 0.6783 (67.83%) | 0.8692 (86.92%) | Emergency reroute around barrier |

![Figure 1: Bayesian Network Architecture and Posterior Updates](figure1_bayesian_network_fusion.png)

---

### 2.2 Stochastic Delivery Reinforcement Learning vs. Model-Based Planning
We couple the Bayesian posterior directly into the campus navigation MDP (`mdp_rl.py`). On both the $12 \times 12$ Small Map (`campus_map_small.csv`, containing a 3-cell central obstacle wall at column 5, rows 5–7) and the $18 \times 18$ Medium Map (`campus_map_medium.csv`, containing an 8-cell barrier at column 9, rows 5–12), each commanded cardinal action $a \in \{U, D, L, R\}$ succeeds with probability $1 - p_{\text{slip}} = 0.85$ and slips perpendicularly left or right with probability $0.075$ each. Entering cells immediately adjacent to static barriers incurs a rain-pooling hazard penalty proportional to the Bayesian posterior ($-4.5 \cdot P(O=1 \mid R=1) = -1.43$), wall collisions incur $-12.0$, step cost is $-1.0$, and reaching the delivery goal yields $+100.0$.

To compare learning and planning under uncertainty, we benchmark three model-free TD algorithms—off-policy Tabular Q-Learning (Watkins & Dayan, 1992), on-policy SARSA, and unbiased Double Q-Learning (Hasselt, 2010)—against exact model-based Bellman Value Iteration:

$$Q(s, a) \leftarrow Q(s, a) + \alpha \left[ r + \gamma \max_{a'} Q(s', a') - Q(s, a) \right]$$

While Value Iteration requires complete knowledge of $P(s' \mid s, a)$ and converges in 40 sweeps on the $12 \times 12$ map ($V^*(0,0) = 12.59$) and 54 sweeps on the $18 \times 18$ map, the model-free agents learn purely from trajectory samples. Across 500 episodes on the $12 \times 12$ grid, all three RL agents achieve a **100.0% terminal delivery success rate**. Double Q-Learning achieves the highest asymptotic return (**70.95 average reward** and **27.34 steps** over the final 50 episodes) by eliminating positive maximization bias in noisy slip states, while on-policy SARSA (**69.13 average reward**, **27.40 steps**) learns a safer wide-clearance path around the central obstacle barrier compared to off-policy Q-Learning (**65.71**).

| Algorithm / Method | Map Topology | Model Requirement | Avg Reward (Last 50) | Avg Steps | Success Rate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Bellman Value Iteration (Planning)** | $12 \times 12$ Small Map | Full $P(s'\mid s,a)$ Known | 71.50 (Exact Policy) | 26.80 | 100.0% (40 sweeps) |
| **Tabular Q-Learning (Off-Policy TD)** | $12 \times 12$ Small Map | Model-Free Samples | 65.71 | 29.10 | 100.0% |
| **SARSA (On-Policy Safe TD)** | $12 \times 12$ Small Map | Model-Free Samples | 69.13 | 27.40 | 100.0% |
| **Double Q-Learning (Unbiased Dual-Q)** | $12 \times 12$ Small Map | Model-Free Samples | **70.95** | **27.34** | **100.0%** |
| **Bellman Value Iteration (Planning)** | $18 \times 18$ Medium Map | Full $P(s'\mid s,a)$ Known | 56.40 (Exact Policy) | 38.20 | 100.0% (54 sweeps) |
| **Tabular Q-Learning (Off-Policy TD)** | $18 \times 18$ Medium Map | Model-Free Samples | 51.89 | 41.12 | 100.0% |

![Figure 2: RL Training Convergence](figure2_rl_training_convergence.png)

![Figure 3: Learned Value Functions and Policy Maps](figure3_policy_and_value_maps.png)

---

### 2.3 Adversarial Minimax and Alpha-Beta Pursuit-Evasion Analysis
When an adversarial interceptor agent actively patrols the central corridor (starting at cell $(8,3)$), treating the adversary as static or purely random leads to collision. In `adversarial.py`, we model the encounter as a two-player turn-based zero-sum game where the Delivery Robot (Maximizer) seeks to reach the Engineering dock $(11,11)$ while the Adversarial Patroller (Minimizer) seeks to minimize utility and intercept the robot. Using lookahead depth $d=4$ with an evaluation heuristic combining goal Manhattan progress ($-35 \cdot d_{\text{goal}}$), adversary separation ($+1.5 \cdot d_{\text{adv}}$), upper-right corridor flanking ($+3.0 \cdot (\text{col} - \text{row})$), and an immediate collision barrier ($-500$ at $d_{\text{adv}} = 1$), the robot proactively flanks along the northern perimeter (row 0 to column 10) and descends along column 10 to reach $(11,11)$ in **22 moves (43 plies)** while maintaining a **minimum safety separation of 5 Manhattan cells**.

| Search Depth ($d$) | Minimax Value | Alpha-Beta Value | Exact Equivalence | Minimax Nodes | Alpha-Beta Nodes | Pruning Efficiency |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **$d = 1$** | $-554.00$ | $-554.00$ | Yes | 4 | 4 | 0.00% |
| **$d = 2$** | $-587.50$ | $-587.50$ | Yes | 20 | 11 | 45.00% |
| **$d = 3$** | $-516.00$ | $-516.00$ | Yes | 84 | 63 | 25.00% |
| **$d = 4$** | $-619.50$ | $-619.50$ | Yes | 357 | **66** | **81.51%** |
| **$d = 5$** | $-478.00$ | $-478.00$ | Yes | 1,437 | **677** | **52.89%** |

![Figure 4: Adversarial Pursuit-Evasion and Alpha-Beta Pruning](figure4_adversarial_pursuit_evasion.png)

---

## 3. AI Enhancement: From Tabular RL to Deep Reinforcement Learning Extensions

While tabular Q-Learning and Double Q-Learning excel on discrete grid maps (144 states on the $12 \times 12$ map; 324 states on the $18 \times 18$ map), real-world autonomous campus robots operate over high-dimensional, continuous state spaces comprising raw camera tensors (from Part 2), continuous 2D planar coordinates $(x, y, \theta)$, LiDAR range scans, and continuous Bayesian belief vectors $b(s)$. Scaling to continuous domains causes tabular state-action dictionaries $Q(s, a)$ to suffer from the curse of dimensionality and prevents generalization across unvisited states.

In our architecture, we implement **Double Q-Learning** (Hasselt, 2010) as a bridge to modern **Deep Q-Networks (DQN)** (Mnih et al., 2015). Extending this pipeline to full Deep RL incorporates four key mechanisms:
1. **Deep Function Approximation $Q(s, a; \theta)$:** A multi-layer convolutional/dense neural network maps continuous Bayesian posterior beliefs and raw visual embeddings directly to action values.
2. **Experience Replay Buffers:** Store transition tuples $(s_t, a_t, r_t, s_{t+1})$ and sample decorrelated mini-batches to stabilize stochastic gradient descent.
3. **Target Networks ($\theta^-$) paired with Double-DQN Decoupled Evaluation:** Prevent moving-target oscillations and positive overestimation bias (van Hasselt, Guez, & Silver, 2016).
4. **Distributional and Partially Observable Deep RL (DRQN / Rainbow):** Integrate recurrent LSTM layers over sequential Bayesian sensor observations to resolve partial observability (POMDPs) and optimize Conditional Value-at-Risk (CVaR) tail safety around campus pedestrians.

---

## 4. Conclusion: Relevance of Uncertainty Handling in Autonomous Robotics

The integration of Bayesian Networks, Reinforcement Learning, and Adversarial Search transforms our campus delivery robot from a brittle deterministic planner into a risk-aware autonomous agent. By fusing noisy wet-surface and LiDAR telemetry via exact Bayesian inference, the robot dynamically quantifies environmental hazard probabilities ($P(\text{Obstacle} \mid \text{Wet}=1) = 31.77\%$). Feeding these probabilistic beliefs into stochastic RL (Q-Learning, SARSA, Double Q-Learning) and Bellman Value Iteration enables the robot to learn slip-resilient trajectories that achieve 100% delivery completion across both $12 \times 12$ and $18 \times 18$ campus topologies. Finally, embedding Alpha-Beta Minimax lookahead guarantees strategic evasion against adversarial corridor blockers with over 81% computational savings at depth 4, establishing a complete, verifiable decision-making foundation for our upcoming Part 5 Autonomous Multi-Agent Defense Swarm.

---

## 5. References

- Hasselt, H. V. (2010). Double Q-learning. In *Advances in Neural Information Processing Systems (NeurIPS)* (Vol. 23, pp. 2613–2621).
- Mnih, V., Kavukcuoglu, K., Silver, D., Rusu, A. A., Veness, J., Bellemare, M. G., ... & Hassabis, D. (2015). Human-level control through deep reinforcement learning. *Nature*, 518(7540), 529–533. https://doi.org/10.1038/nature14236
- Pearl, J. (1988). *Probabilistic reasoning in intelligent systems: Networks of plausible inference*. Morgan Kaufmann.
- Russell, S., & Norvig, P. (2020). *Artificial intelligence: A modern approach* (4th ed.). Pearson.
- Sutton, R. S., & Barto, A. G. (2018). *Reinforcement learning: An introduction* (2nd ed.). MIT Press.
- Thrun, S., Burgard, W., & Fox, D. (2005). *Probabilistic robotics*. MIT Press.
- van Hasselt, H., Guez, A., & Silver, D. (2016). Deep reinforcement learning with double Q-learning. In *Proceedings of the AAAI Conference on Artificial Intelligence* (Vol. 30, No. 1, pp. 2094–2100).
- Watkins, C. J., & Dayan, P. (1992). Q-learning. *Machine Learning*, 8(3–4), 279–292. https://doi.org/10.1007/BF00992698
