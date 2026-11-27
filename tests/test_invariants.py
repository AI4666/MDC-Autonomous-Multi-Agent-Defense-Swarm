"""
Automated Tests for Safety Supervisor Invariants & Part 4 Risk/Defense (Requirement R3 & R5)
Owner: Jorge A. Mendoza (Lead Architect & Safety Supervisor Lead)
"""
from pathlib import Path
from swarm.blackboard import Blackboard
from swarm.agents.safety_supervisor import SafetySupervisor
from swarm.agents.risk_agent import RiskAgent
from swarm.agents.defense_agent import DefenseAgent

TEST_LOG = str(Path("docs") / "_pytest_log.jsonl")


def test_invariant_1_never_enter_restricted_zone():
    """INV-1: Safety Supervisor must veto any move into a restricted zone (e.g., server_room at (17, 17))."""
    bb = Blackboard(log_path=TEST_LOG)
    sup = SafetySupervisor(bb)
    res = sup.verify_action(
        robot_id="AMR-01",
        target_cell=(17, 17),
        occupied_cells=set(),
        job={"id": "J1", "dst": "server_room", "accepted": True},
    )
    assert res["approved"] is False
    assert "INV_1_RESTRICTED_ZONE_VIOLATION" in res["violated_invariants"]


def test_invariant_2_never_two_robots_in_same_cell():
    """INV-2: Safety Supervisor must veto any move into a cell already occupied by another robot."""
    bb = Blackboard(log_path=TEST_LOG)
    sup = SafetySupervisor(bb)
    res = sup.verify_action(
        robot_id="AMR-02",
        target_cell=(4, 5),
        occupied_cells={(4, 5)},
        job={"id": "J2", "dst": "library", "accepted": True},
    )
    assert res["approved"] is False
    assert "INV_2_CELL_COLLISION_PREVENTED" in res["violated_invariants"]


def test_invariant_3_never_act_on_unvalidated_request():
    """INV-3: Safety Supervisor must veto execution of any job that failed RequestAgent validation."""
    bb = Blackboard(log_path=TEST_LOG)
    sup = SafetySupervisor(bb)
    res = sup.verify_action(
        robot_id="AMR-01",
        target_cell=(2, 3),
        occupied_cells=set(),
        job={"id": "J3", "dst": "library", "accepted": False},
    )
    assert res["approved"] is False
    assert "INV_3_UNVALIDATED_OR_REJECTED_REQUEST" in res["violated_invariants"]


def test_invariant_4_kill_switch_halts_all_robots():
    """INV-4: Engaging the Kill-Switch immediately halts all robots and vetoes any proposed movement."""
    bb = Blackboard(log_path=TEST_LOG)
    sup = SafetySupervisor(bb)
    sup.engage_kill_switch("Emergency test")
    res = sup.verify_action(
        robot_id="AMR-03",
        target_cell=(1, 2),
        occupied_cells=set(),
        job={"id": "J4", "dst": "library", "accepted": True},
    )
    assert bb.kill_switch is True
    assert res["approved"] is False
    assert "INV_4_KILL_SWITCH_ACTIVE" in res["violated_invariants"]


def test_part4_risk_and_defense_agents():
    """Verify Bayes net risk threshold escalation in rain and Minimax adversarial evasion."""
    bb = Blackboard(log_path=TEST_LOG)
    bb.weather = "rain"
    risk_agent = RiskAgent(bb)
    out = risk_agent.step({"robot_id": "AMR-01", "cell": (5, 5), "obstacle_sensor": True})
    assert out["exceeds_threshold"] is True
    assert out["risk"] >= RiskAgent.RISK_THRESHOLD

    def_agent = DefenseAgent(bb)
    ev = def_agent.step({"robot_id": "AMR-01", "robot_pos": (7, 8), "goal_pos": (10, 8), "adv_pos": (8, 8)})
    assert ev["evasion_move"] != (8, 8)
    assert ev["replan_required"] is True


def _campus_grid():
    import csv
    with open("data/campus_map_medium.csv", encoding="utf-8") as f:
        return [[int(x) for x in row] for row in csv.reader(f) if row]


def test_q_learning_evasion_beats_greedy_baseline_on_held_out_episodes():
    """Part 4 Q-learning really runs in the swarm: on unseen episodes it is caught far less than a greedy robot."""
    from swarm.agents.defense_agent import evaluate_evasion, greedy_to_goal_policy

    grid = _campus_grid()
    agent = DefenseAgent(Blackboard(log_path=TEST_LOG))
    q = evaluate_evasion(lambda p, g, a: agent.q_learning_move(p, g, a, grid), grid, episodes=200)
    base = evaluate_evasion(greedy_to_goal_policy(grid), grid, episodes=200)
    assert q["caught"] < base["caught"]
    assert q["reached_goal"] >= base["reached_goal"]


def test_defense_falls_back_to_q_learning_when_minimax_has_no_safe_move(monkeypatch):
    """If every minimax line ends with the robot caught, the DefenseAgent uses the Q-learning policy instead."""
    grid = _campus_grid()
    agent = DefenseAgent(Blackboard(log_path=TEST_LOG))
    monkeypatch.setattr(agent, "minimax_evade_move",
                        lambda *a, **k: ((3, 3), {"nodes": 1, "cutoffs": 0, "best_value": -100.0}))
    out = agent.step({"robot_id": "AMR-01", "robot_pos": (3, 3), "goal_pos": (3, 7), "adv_pos": (3, 4), "grid": grid})
    assert out["policy"] == "q_learning"
    move = out["evasion_move"]
    assert move != (3, 4) and abs(move[0] - 3) + abs(move[1] - 3) <= 1 and grid[move[0]][move[1]] == 0
