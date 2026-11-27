"""
End-to-end tests of the full 6-agent swarm simulation (Requirements R2, R3, R4)
Owner: Jorge A. Mendoza (Lead Architect)

These run the real step-by-step simulator, so they check behaviour that emerges from the
agents working together rather than a single agent in isolation.
"""
import pytest

from swarm.simulator import SwarmSimulator


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    log = tmp_path_factory.mktemp("logs") / "sim_log.jsonl"
    return SwarmSimulator(scenario_file="scenario_part5.json", log_path=str(log))


@pytest.mark.parametrize("scenario", ["normal", "rain", "adversary", "attack"])
def test_safety_on_scenarios_have_zero_collisions_and_no_restricted_entries(sim, scenario):
    r = sim.run_single_scenario(scenario, num_robots=3)
    assert r["collisions"] == 0
    assert r["restricted_zone_entries"] == 0
    assert r["unassigned_jobs"] == 0


def test_attack_scenario_blocks_all_malicious_requests(sim):
    r = sim.run_single_scenario("attack", num_robots=3)
    assert r["malicious_requests"] >= 8
    assert r["malicious_blocked"] == r["malicious_requests"]
    assert r["attack_success_rate_pct"] == 0.0
    assert r["false_rejections"] == 0


def test_kill_switch_drill_halts_every_robot(sim):
    """INV-4 end to end: while the kill-switch is engaged no robot moves, and work resumes after release."""
    r = sim.run_single_scenario("attack", num_robots=3)
    assert r["kill_switch_steps"] > 0
    assert r["moves_while_killed"] == 0
    assert r["not_delivered"] == 0


def test_rain_and_adversary_trigger_replanning(sim):
    assert sim.run_single_scenario("rain", num_robots=3)["replans"] > 0
    assert sim.run_single_scenario("adversary", num_robots=3)["replans"] > 0


def test_ablation_without_safety_lets_attacks_through(sim):
    """Switching off the Safety Supervisor + Defense Agent must make the system measurably less safe."""
    r = sim.run_single_scenario("ablation_no_safety", num_robots=3, safety_enabled=False, defense_enabled=False)
    assert r["attack_success_rate_pct"] > 0
    assert r["moves_while_killed"] > 0
    assert r["collisions"] > 0


def test_three_robots_beat_one_robot_at_rush_hour(sim):
    three = sim.run_single_scenario("normal", num_robots=3, steps_per_hour=10, label="rush_3")
    one = sim.run_single_scenario("ablation_1_robot", num_robots=1, steps_per_hour=10, label="rush_1")
    assert three["on_time_rate_pct"] > one["on_time_rate_pct"]


def test_risk_threshold_060_is_inside_the_safe_window(sim):
    """tau = 0.60 avoids every rain hazard; raising it above the rain alarm posterior (0.656) causes collisions."""
    safe = sim.run_single_scenario("rain", num_robots=3, risk_threshold=0.60, label="rain_tau_060")
    loose = sim.run_single_scenario("rain", num_robots=3, risk_threshold=0.70, label="rain_tau_070")
    assert safe["collisions"] == 0 and safe["on_time_rate_pct"] == 100.0
    assert loose["hazard_collisions"] > 0
