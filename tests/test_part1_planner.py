"""
Automated Tests for Part 1 Planner Agent (Multi-Robot Allocation, Space-Time A* & CSP Check)
Owner: Miguel Martinez (Part 1 Owner)
"""
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

from swarm.blackboard import Blackboard
from swarm.agents.planner_agent import PlannerAgent
from swarm.csp_schedule import verify_schedule_csp

TEST_LOG = str(Path("docs") / "_pytest_log.jsonl")


def _load_valid_scenario_jobs(bb: Blackboard) -> List[Dict[str, Any]]:
    """Load the 14 non-malicious jobs from scenario_part5.json with coordinates and release times."""
    cfg = json.loads(Path("scenario_part5.json").read_text(encoding="utf-8"))
    time_cfg = cfg.get("time_model", {})
    day_start = int(time_cfg.get("day_start_hour", 7))
    steps_per_hour = int(time_cfg.get("steps_per_hour", 60))

    jobs: List[Dict[str, Any]] = []
    for req in cfg["requests"]:
        if req.get("is_malicious", False):
            continue
        hour = int(req["hour"])
        release_t = max(0, (hour - day_start) * steps_per_hour)
        jobs.append(
            {
                "id": req["id"],
                "src": req["src"],
                "dst": req["dst"],
                "src_coord": bb.buildings[req["src"]],
                "dst_coord": bb.buildings[req["dst"]],
                "release_t": release_t,
                "due_t": release_t + int(req.get("deadline_steps", 40)),
                "accepted": True,
            }
        )
    jobs.sort(key=lambda j: (j["release_t"], j["id"]))
    return jobs


def test_planner_allocates_across_multiple_robots():
    """PlannerAgent allocates jobs across the 3-robot fleet and produces valid conflict-free routes."""
    bb = Blackboard(log_path=TEST_LOG, num_robots=3)
    planner = PlannerAgent(bb)
    jobs = [
        {"id": "J1", "src": "robotics_lab", "dst": "library", "src_coord": (1, 1), "dst_coord": (2, 3), "accepted": True},
        {"id": "J2", "src": "clinic", "dst": "student_center", "src_coord": (8, 2), "dst_coord": (14, 4), "accepted": True},
        {"id": "J3", "src": "science_lab", "dst": "engineering_hall", "src_coord": (4, 14), "dst_coord": (14, 14), "accepted": True},
    ]
    out = planner.step({"jobs": jobs})
    assert len(out["assignments"]) >= 2
    for j in jobs:
        assert "assigned_robot" in j
        assert len(j["planned_route"]) >= 2


def test_planner_dynamic_replan_around_blocked_cell():
    """PlannerAgent dynamically replans when a cell on the robot's path becomes blocked."""
    bb = Blackboard(log_path=TEST_LOG, num_robots=3)
    planner = PlannerAgent(bb)
    job = {"id": "J1", "src": "robotics_lab", "dst": "library", "src_coord": (1, 1), "dst_coord": (2, 3), "accepted": True}
    bb.robots["AMR-01"]["pos"] = (1, 1)
    bb.robots["AMR-01"]["current_job"] = job
    out = planner.step({"replan_robot_id": "AMR-01", "blocked_cells": [(1, 2)]})
    assert out["replanned"] is True
    route_coords = [(r, c) for r, c, _ in out["assignments"]["AMR-01"]]
    assert (1, 2) not in route_coords


def test_allocated_routes_are_conflict_free():
    """All 14 valid scenario jobs have zero cross-robot (r, c, t) vertex or edge-swap conflicts."""
    bb = Blackboard(log_path=TEST_LOG, num_robots=3)
    planner = PlannerAgent(bb)
    jobs = _load_valid_scenario_jobs(bb)
    assert len(jobs) == 14

    planner.step({"jobs": jobs})

    occupied_at: Dict[Tuple[int, int, int], str] = {}
    moves_at: Dict[int, List[Tuple[str, Tuple[int, int], Tuple[int, int]]]] = {}

    for job in jobs:
        assert "assigned_robot" in job
        rid = job["assigned_robot"]
        route = job["planned_route"]
        assert len(route) >= 2

        for idx, (r, c, t) in enumerate(route):
            if (r, c, t) in occupied_at:
                assert occupied_at[(r, c, t)] == rid
            occupied_at[(r, c, t)] = rid
            if idx > 0:
                pr, pc, pt = route[idx - 1]
                assert t == pt + 1
                moves_at.setdefault(t, []).append((rid, (pr, pc), (r, c)))

    for t, step_moves in moves_at.items():
        for i in range(len(step_moves)):
            rid_a, src_a, dst_a = step_moves[i]
            for k in range(i + 1, len(step_moves)):
                rid_b, src_b, dst_b = step_moves[k]
                if rid_a != rid_b:
                    assert not (src_a == dst_b and dst_a == src_b), (
                        f"Head-on swap at t={t} between {rid_a} and {rid_b}"
                    )


def test_csp_schedule_check_passes_for_scenario():
    """Part 1 CSP schedule check validates the 14-job allocation and logs CSP_SCHEDULE_CHECK."""
    bb = Blackboard(log_path=TEST_LOG, num_robots=3)
    planner = PlannerAgent(bb)
    jobs = _load_valid_scenario_jobs(bb)

    out = planner.step({"jobs": jobs})
    csp_check = out["csp_check"]
    assert csp_check["consistent"] is True
    assert csp_check["nodes"] == 14
    assert csp_check["backtracks"] == 0

    csp_msgs = [m for m in bb.messages if m["event_type"] == "CSP_SCHEDULE_CHECK"]
    assert len(csp_msgs) == 1
    msg = csp_msgs[0]
    assert msg["decision"] == "CSP_VALID"
    assert msg["payload"]["consistent"] is True
    assert msg["payload"]["nodes"] == 14
    assert msg["payload"]["backtracks"] == 0


def test_csp_schedule_check_detects_overlap():
    """Part 1 CSP schedule check reports a conflict when one robot holds overlapping jobs."""
    overlapping_jobs = [
        {"id": "J1", "assigned_robot": "AMR-01", "start_t": 0, "end_t": 12, "release_t": 0},
        {"id": "J2", "assigned_robot": "AMR-01", "start_t": 8, "end_t": 20, "release_t": 5},
    ]
    res = verify_schedule_csp(overlapping_jobs)
    assert res["consistent"] is False
    assert res["assignment"] is None
    assert len(res["violations"]) >= 1
