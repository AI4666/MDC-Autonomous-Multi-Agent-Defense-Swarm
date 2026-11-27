"""
bayes_net.py - Bayesian Network for Robotic Sensor Fusion & Uncertainty Modeling
Supports:
  1. Exact Variable Enumeration Inference over Weather (W), Wet Sensor (R), and Obstacle (O).
  2. Multi-Sensor Fusion extending the DAG with LiDAR/Vision detection (L) and Wheel Slip (S).
  3. Maximum Likelihood Estimation (MLE) & Laplace-smoothed CPT learning from data/bayes/sensor_readings.csv.
  4. Spatial Risk Map Belief Updating across campus grid maps under meteorological uncertainty.
"""

import os
import csv
import itertools
from typing import Dict, Any, List, Optional, Tuple


class BayesianNetwork:
    """
    Bayesian Network for campus robot environmental & obstacle uncertainty.
    
    Canonical Causal Structure:
        Weather (W) ---> WetSensor (R)
        Weather (W) ---> Obstacle (O)
        Obstacle (O) --> LidarAlert (L)    [Extended multi-sensor fusion node]
        WetSensor (R) -> WheelSlip (S)     [Extended kinematic hazard node]

    Variables are binary {0, 1}:
      - weather (W): 0 = clear, 1 = rain
      - wet (R):     0 = dry reading, 1 = wet reading
      - obs (O):     0 = clear path, 1 = obstacle/hazard present
      - lidar (L):   0 = no reflection anomaly, 1 = obstacle return detected
      - slip (S):    0 = normal traction, 1 = wheel slip detected
    """

    def __init__(self, factors: Optional[Dict[str, Any]] = None):
        self.factors = factors or {}

        # Default Conditional Probability Tables (CPTs) matching starter specification
        # P(W=1) = 0.30 (Rain), P(W=0) = 0.70 (Clear)
        self.p_w1 = self.factors.get("p_w1", 0.30)

        # P(Wet=1 | W=0) = 0.10, P(Wet=1 | W=1) = 0.85
        self.p_wet1_given_w = self.factors.get("p_wet1_given_w", {0: 0.10, 1: 0.85})

        # P(Obs=1 | W=0) = 0.20, P(Obs=1 | W=1) = 0.35
        self.p_obs1_given_w = self.factors.get("p_obs1_given_w", {0: 0.20, 1: 0.35})

        # Extended Sensor Fusion CPTs:
        # LiDAR/Vision detector: P(Lidar=1 | Obs, W)
        # Rain degrades optical/LiDAR clarity (higher false positive & false negative rates in rain)
        self.p_lidar1_given_obs_w = self.factors.get(
            "p_lidar1_given_obs_w",
            {
                (0, 0): 0.05,  # False alarm in clear weather
                (0, 1): 0.22,  # Rain scatter false alarm
                (1, 0): 0.94,  # True detection in clear weather
                (1, 1): 0.78,  # Degraded detection in rain
            },
        )

        # Wheel Slip sensor: P(Slip=1 | Wet)
        self.p_slip1_given_wet = self.factors.get("p_slip1_given_wet", {0: 0.04, 1: 0.65})

        self.empirical_summary: Dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Starter-Compatible CPT Accessors
    # ------------------------------------------------------------------
    def prob_weather(self, w: int) -> float:
        """Prior distribution P(Weather = w)."""
        return (1.0 - self.p_w1) if w == 0 else self.p_w1

    def prob_wet(self, w: int, r: int) -> float:
        """Conditional distribution P(Wet = r | Weather = w)."""
        p1 = self.p_wet1_given_w[w]
        return p1 if r == 1 else (1.0 - p1)

    def prob_obs(self, w: int, o: int) -> float:
        """Conditional distribution P(Obstacle = o | Weather = w)."""
        p1 = self.p_obs1_given_w[w]
        return p1 if o == 1 else (1.0 - p1)

    def prob_lidar(self, o: int, w: int, l: int) -> float:
        """Conditional distribution P(Lidar = l | Obstacle = o, Weather = w)."""
        p1 = self.p_lidar1_given_obs_w[(o, w)]
        return p1 if l == 1 else (1.0 - p1)

    def prob_slip(self, r: int, s: int) -> float:
        """Conditional distribution P(Slip = s | Wet = r)."""
        p1 = self.p_slip1_given_wet[r]
        return p1 if s == 1 else (1.0 - p1)

    # ------------------------------------------------------------------
    # Exact Inference by Enumeration
    # ------------------------------------------------------------------
    def query(self, var: str, evidence: Optional[Dict[str, int]] = None) -> Dict[int, float]:
        """
        Exact probabilistic inference by enumeration: P(var | evidence).
        
        Supported target variables (`var`):
          - "obs" or "obstacle": Obstacle presence O in {0, 1}
          - "weather" or "w":    Weather condition W in {0, 1}
          - "wet" or "r":        Wetness sensor reading R in {0, 1}
          - "lidar" or "l":      LiDAR anomaly L in {0, 1}
          - "slip" or "s":       Wheel slip S in {0, 1}

        Supported evidence keys in `evidence`:
          - "weather", "wet", "obs"/"obstacle", "lidar", "slip"
        """
        evidence = evidence or {}
        var_norm = self._normalize_var_name(var)
        ev_norm = {self._normalize_var_name(k): v for k, v in evidence.items() if v is not None}

        # Check if extended sensors are referenced in query or evidence
        use_extended = (var_norm in ("lidar", "slip")) or ("lidar" in ev_norm) or ("slip" in ev_norm)

        vals = [0, 1]
        total = {v: 0.0 for v in vals}

        if not use_extended:
            # Core 3-variable enumeration (W, R, O) - exact match with starter semantics
            for W, R, O in itertools.product(vals, vals, vals):
                assign = {"weather": W, "wet": R, "obs": O}
                if not self._matches_evidence(assign, ev_norm):
                    continue
                prob = self.prob_weather(W) * self.prob_wet(W, R) * self.prob_obs(W, O)
                total[assign[var_norm]] += prob
        else:
            # Full 5-variable multi-sensor fusion enumeration (W, R, O, L, S)
            for W, R, O, L, S in itertools.product(vals, vals, vals, vals, vals):
                assign = {"weather": W, "wet": R, "obs": O, "lidar": L, "slip": S}
                if not self._matches_evidence(assign, ev_norm):
                    continue
                prob = (
                    self.prob_weather(W)
                    * self.prob_wet(W, R)
                    * self.prob_obs(W, O)
                    * self.prob_lidar(O, W, L)
                    * self.prob_slip(R, S)
                )
                total[assign[var_norm]] += prob

        s = sum(total.values())
        if s <= 0.0:
            return {0: 0.5, 1: 0.5}
        return {k: v / s for k, v in total.items()}

    def joint_distribution_table(self) -> List[Dict[str, Any]]:
        """Returns the complete 8-row joint probability table over (Weather, Wet, Obstacle)."""
        rows = []
        for W, R, O in itertools.product([0, 1], [0, 1], [0, 1]):
            p = self.prob_weather(W) * self.prob_wet(W, R) * self.prob_obs(W, O)
            rows.append({
                "Weather": "Rain (1)" if W == 1 else "Clear (0)",
                "W": W,
                "Wet": R,
                "Obstacle": O,
                "Joint_Prob": round(p, 6),
            })
        return rows

    # ------------------------------------------------------------------
    # Empirical Parameter Estimation from CSV
    # ------------------------------------------------------------------
    @classmethod
    def from_csv(cls, csv_path: str, laplace_alpha: float = 1.0, blend_weight: float = 0.0) -> "BayesianNetwork":
        """
        Loads sensor_readings.csv and computes empirical & Laplace-smoothed CPTs.
        If `blend_weight > 0`, blends the empirical Laplace CPTs with the domain prior CPTs
        (Bayesian Dirichlet prior updating), otherwise uses pure domain prior if blend_weight == 0.0
        or pure empirical Laplace if blend_weight == 1.0.
        """
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"Sensor readings file not found: {csv_path}")

        records = []
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                w_raw = str(row["weather"]).strip().lower()
                w = 1 if w_raw in ("rain", "1", "true", "wet", "storm") else 0
                r = int(row["wet"])
                o = int(row["obstacle"])
                records.append((w, r, o))

        n_total = len(records)
        w1_count = sum(1 for w, _, _ in records if w == 1)
        w0_count = n_total - w1_count

        # Empirical counts
        wet1_w0 = sum(1 for w, r, _ in records if w == 0 and r == 1)
        wet1_w1 = sum(1 for w, r, _ in records if w == 1 and r == 1)
        obs1_w0 = sum(1 for w, _, o in records if w == 0 and o == 1)
        obs1_w1 = sum(1 for w, _, o in records if w == 1 and o == 1)

        # Raw MLE
        mle_p_w1 = w1_count / n_total if n_total else 0.3
        mle_wet_w0 = wet1_w0 / w0_count if w0_count else 0.1
        mle_wet_w1 = wet1_w1 / w1_count if w1_count else 0.85
        mle_obs_w0 = obs1_w0 / w0_count if w0_count else 0.2
        mle_obs_w1 = obs1_w1 / w1_count if w1_count else 0.35

        # Laplace-smoothed estimates
        lap_p_w1 = (w1_count + laplace_alpha) / (n_total + 2 * laplace_alpha)
        lap_wet_w0 = (wet1_w0 + laplace_alpha) / (w0_count + 2 * laplace_alpha)
        lap_wet_w1 = (wet1_w1 + laplace_alpha) / (w1_count + 2 * laplace_alpha)
        lap_obs_w0 = (obs1_w0 + laplace_alpha) / (w0_count + 2 * laplace_alpha)
        lap_obs_w1 = (obs1_w1 + laplace_alpha) / (w1_count + 2 * laplace_alpha)

        # Default domain priors
        prior_w1 = 0.30
        prior_wet = {0: 0.10, 1: 0.85}
        prior_obs = {0: 0.20, 1: 0.35}

        # Blended parameters
        bw = max(0.0, min(1.0, blend_weight))
        factors = {
            "p_w1": (1 - bw) * prior_w1 + bw * lap_p_w1,
            "p_wet1_given_w": {
                0: (1 - bw) * prior_wet[0] + bw * lap_wet_w0,
                1: (1 - bw) * prior_wet[1] + bw * lap_wet_w1,
            },
            "p_obs1_given_w": {
                0: (1 - bw) * prior_obs[0] + bw * lap_obs_w0,
                1: (1 - bw) * prior_obs[1] + bw * lap_obs_w1,
            },
        }

        bn = cls(factors)
        bn.empirical_summary = {
            "csv_path": csv_path,
            "num_records": n_total,
            "records": [{"weather": "rain" if w else "clear", "wet": r, "obstacle": o} for w, r, o in records],
            "counts": {
                "w0_clear": w0_count,
                "w1_rain": w1_count,
                "wet1_given_w0": wet1_w0,
                "wet1_given_w1": wet1_w1,
                "obs1_given_w0": obs1_w0,
                "obs1_given_w1": obs1_w1,
            },
            "mle_estimates": {
                "P(W=1)": round(mle_p_w1, 4),
                "P(Wet=1|W=0)": round(mle_wet_w0, 4),
                "P(Wet=1|W=1)": round(mle_wet_w1, 4),
                "P(Obs=1|W=0)": round(mle_obs_w0, 4),
                "P(Obs=1|W=1)": round(mle_obs_w1, 4),
            },
            "laplace_smoothed": {
                "P(W=1)": round(lap_p_w1, 4),
                "P(Wet=1|W=0)": round(lap_wet_w0, 4),
                "P(Wet=1|W=1)": round(lap_wet_w1, 4),
                "P(Obs=1|W=0)": round(lap_obs_w0, 4),
                "P(Obs=1|W=1)": round(lap_obs_w1, 4),
            },
        }
        return bn

    # ------------------------------------------------------------------
    # Comprehensive Diagnostic Suite for Report & Pipeline
    # ------------------------------------------------------------------
    def evaluate_scenario_battery(self) -> List[Dict[str, Any]]:
        """
        Evaluates a comprehensive battery of single-sensor and multi-sensor
        fusion scenarios to quantify how Bayesian evidence updates obstacle
        and weather posterior probabilities.
        """
        scenarios = [
            ("Prior (No Sensor Evidence)", {}),
            ("Wet Sensor = 0 (Dry Surface)", {"wet": 0}),
            ("Wet Sensor = 1 (Wet Surface)", {"wet": 1}),
            ("Weather = Clear (W=0 Direct)", {"weather": 0}),
            ("Weather = Rain (W=1 Direct)", {"weather": 1}),
            ("Multi-Sensor: Wet=1 + Slip=1", {"wet": 1, "slip": 1}),
            ("Multi-Sensor: Wet=0 + Lidar=0 (Clear Scan)", {"wet": 0, "lidar": 0}),
            ("Multi-Sensor: Wet=1 + Lidar=0 (Rain, No LiDAR Hit)", {"wet": 1, "lidar": 0}),
            ("Multi-Sensor: Wet=0 + Lidar=1 (Clear, LiDAR Hit)", {"wet": 0, "lidar": 1}),
            ("Multi-Sensor: Wet=1 + Lidar=1 (Rain + LiDAR Hit)", {"wet": 1, "lidar": 1}),
            ("Full Fusion: Wet=1 + Slip=1 + Lidar=1", {"wet": 1, "slip": 1, "lidar": 1}),
        ]

        results = []
        for name, ev in scenarios:
            p_obs = self.query("obs", ev)
            p_weather = self.query("weather", ev)
            results.append({
                "scenario": name,
                "evidence": ev,
                "P(Obs=0|E)": round(p_obs[0], 4),
                "P(Obs=1|E)": round(p_obs[1], 4),
                "P(Rain=1|E)": round(p_weather[1], 4),
            })
        return results

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _normalize_var_name(name: str) -> str:
        n = name.strip().lower()
        mapping = {
            "w": "weather",
            "weather": "weather",
            "rain": "weather",
            "r": "wet",
            "wet": "wet",
            "wetsensor": "wet",
            "o": "obs",
            "obs": "obs",
            "obstacle": "obs",
            "l": "lidar",
            "lidar": "lidar",
            "s": "slip",
            "slip": "slip",
        }
        if n not in mapping:
            raise ValueError(f"Unknown Bayesian Network variable: '{name}'")
        return mapping[n]

    @staticmethod
    def _matches_evidence(assign: Dict[str, int], evidence: Dict[str, int]) -> bool:
        for k, v in evidence.items():
            if assign.get(k) != v:
                return False
        return True
