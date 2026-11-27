# Project Part 4: Probabilistic Reasoning, Reinforcement Learning & Adversarial Search

**Course:** CAI4505C – Artificial Intelligence  
**Institution:** School of Engineering and Technology, Miami Dade College  
**Authors:** Jorge Mendoza, Miguel Martinez, Alexis Zisopulos, and Jaime Flórez  
**Date:** November 18, 2026  

---

## 📋 Executive Overview

In Part 4, we design, implement, and verify an integrated **Decision-Under-Uncertainty & Game-Theoretic Reasoning Subsystem** for an autonomous campus delivery robot operating under weather-induced sensor noise, stochastic wheel slip, and adversarial transit obstructions:
1. **Bayesian Network Sensor Fusion (`bayes_net.py`):** Implements exact variable enumeration inference over a 5-node causal DAG (`Weather`, `WetSensor`, `Obstacle`, `WheelSlip`, `LiDAR`), together with Maximum Likelihood Estimation (MLE) and Laplace-smoothed CPT learning from `data/bayes/sensor_readings.csv`.
2. **Stochastic Delivery Reinforcement Learning vs. Planning (`mdp_rl.py`):** Formulates the $12 \times 12$ Small and $18 \times 18$ Medium Campus Maps as stochastic Markov Decision Processes (MDPs) with 15% perpendicular wheel slip and Bayesian posterior hazard penalties. Benchmarks off-policy **Tabular Q-Learning**, on-policy **SARSA**, and unbiased **Double Q-Learning** against exact model-based **Bellman Value Iteration**.
3. **Adversarial Pursuit-Evasion Search (`adversarial.py`):** Implements **Minimax**, **Alpha-Beta Pruning**, and **Expectimax** for a two-player zero-sum pursuit-evasion game on the campus grid, achieving 100% delivery evasion with a 5-cell minimum safety separation and **81.51% node pruning** at depth $d=4$.
4. **End-to-End Integration & Automated Testing (`run_part4.py`, `test_part4.py`):** Runs the complete pipeline, exports structured logs to `src/part4_uncertainty_rl/part4_results.json`, and passes 12 automated unit & integration tests.

---

## 📂 File & Directory Structure

```text
Part 4 Probabilistic Reasoning, RL & Adversarial Search/
│
├── data/
│   ├── bayes/
│   │   └── sensor_readings.csv                      # Empirical weather, wet sensor & obstacle logs
│   ├── maps/
│   │   ├── campus_map_small.csv                     # 12x12 campus grid with 3-cell central wall
│   │   └── campus_map_medium.csv                    # 18x18 campus grid with 8-cell central barrier
│   ├── nlp/
│   │   └── requests.csv                             # Delivery, pickup & escort mission requests
│   └── vision/
│       ├── objects/                                 # Synthetic object images from Part 2
│       └── augmented/                               # Augmented noisy sensor variants
│
├── src/
│   └── part4_uncertainty_rl/
│       └── part4_results.json                       # Complete BN, RL & Minimax deliverable outputs
│
├── bayes_net.py                                     # Bayesian Network exact enumeration & CSV CPT learner
├── mdp_rl.py                                        # Q-Learning, SARSA, Double Q-Learning & Value Iteration
├── adversarial.py                                   # Minimax, Alpha-Beta Pruning & Pursuit-Evasion Engine
├── run_part4.py                                     # Master end-to-end integration pipeline
├── test_part4.py                                    # 12 unit & integration tests (100% pass)
├── generate_visuals.py                              # Publication-quality 300 DPI figure generator
├── build_docx_report.py                             # APA 7th Edition Word report builder
│
├── figure1_bayesian_network_fusion.png              # BN DAG & multi-sensor posterior updates
├── figure2_rl_training_convergence.png              # Episodic reward & step convergence curves
├── figure3_policy_and_value_maps.png                # Learned Q-value heatmaps, policy fields & routes
├── figure4_adversarial_pursuit_evasion.png          # Minimax pursuit-evasion & Alpha-Beta pruning chart
│
├── Part4_Uncertainty_RL_Adversarial_Report.docx     # Formatted 2-3 page APA 7th Edition Word Report
├── Part4_Uncertainty_RL_Adversarial_Report.md       # Formatted APA 7th Edition Markdown Report
└── README.md                                        # Project documentation & execution instructions
```

---

## 🚀 Execution Instructions

### 1. Run the Master Integration Pipeline
```bash
python run_part4.py
```

### 2. Run the Automated Unit & Integration Test Suite
```bash
python -m unittest test_part4.py -v
```

### 3. Regenerate Publication Figures (300 DPI)
```bash
python generate_visuals.py
```

### 4. Rebuild the APA 7th Edition Word Report (`.docx`)
```bash
python build_docx_report.py
```
