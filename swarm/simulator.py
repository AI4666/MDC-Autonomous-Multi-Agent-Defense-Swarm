"""
Multi-Scenario Evaluation & Ablation Simulator (Requirement R4)
Owner: Jorge A. Mendoza & Team

A discrete-time (1 step = 1 minute) simulation of the 6-agent swarm. Nothing in the results is
scripted: deliveries, lateness, replans, vetoes and collisions all come out of the step loop.

Each step:
  1. The kill-switch drill (if configured for the scenario) engages / releases.
  2. Robots finish pickups / deliveries and take their next job from the Planner's allocation.
  3. The adversarial blocker moves toward the next cell of the nearest robot (scenario_part5.json).
  4. Every moving robot proposes its next cell. The Defense Agent reacts to a nearby blocker,
     the Perception + Risk Agents sense the cell (LiDAR noise sampled from the Part 4 CPTs), and the
     Safety Supervisor approves or vetoes the move against its 4 invariants.
  5. Approved moves are applied; physical contacts are counted as collisions.
"""
import csv
import json
import random
import time
from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from swarm.blackboard import Blackboard
from swarm.bridge_3d_twin import DigitalTwinBridge
from swarm.agents import (
    PlannerAgent,
    PerceptionAgent,
    RequestAgent,
    RiskAgent,
    DefenseAgent,
    SafetySupervisor,
)

Cell = Tuple[int, int]
Timed = Tuple[int, int, int]
MOVES4 = ((0, 1), (1, 0), (0, -1), (-1, 0))

ADVERSARY_SCENARIOS = ("adversary", "attack", "ablation_no_safety")
MALICIOUS_SCENARIOS = ("attack", "ablation_no_safety")


def manhattan(a: Cell, b: Cell) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class BlockingAdversary:
    """A robot that tries to stand in the next cell of the nearest swarm robot near its home area."""

    def __init__(self, cfg: Dict[str, Any]):
        self.id = cfg["id"]
        self.pos: Cell = tuple(cfg["pos"])
        self.home: Cell = tuple(cfg["pos"])
        self.patrol: List[Cell] = [tuple(p) for p in cfg.get("patrol", [cfg["pos"]])]
        self.leash = int(cfg.get("leash", 5))
        self.persistence = int(cfg.get("persistence", 12))
        self.cooldown = int(cfg.get("cooldown", 15))
        self.patrol_idx = 0
        self.chase_steps: Dict[str, int] = {}
        self.ignore_until: Dict[str, int] = {}

    def _step_toward(self, goal: Cell, grid: List[List[int]], occupied: Set[Cell]) -> None:
        """One step along a BFS shortest path to `goal` (inside the leash, around robots and walls)."""
        rows, cols = len(grid), len(grid[0])

        def free(n: Cell) -> bool:
            return (0 <= n[0] < rows and 0 <= n[1] < cols and grid[n[0]][n[1]] == 0
                    and n not in occupied and manhattan(n, self.home) <= self.leash)

        if self.pos == goal:
            return
        frontier, parent = deque([self.pos]), {self.pos: None}
        while frontier:
            cur = frontier.popleft()
            if cur == goal:
                break
            for dr, dc in MOVES4:
                n = (cur[0] + dr, cur[1] + dc)
                if n not in parent and (free(n) or n == goal):
                    parent[n] = cur
                    frontier.append(n)
        if goal not in parent:
            return
        step = goal
        while parent[step] != self.pos:
            step = parent[step]
        if free(step):
            self.pos = step

    def step(self, t: int, grid: List[List[int]], robot_pos: Dict[str, Cell], robot_next: Dict[str, Cell]) -> Cell:
        occupied = set(robot_pos.values())
        candidates = [
            (manhattan(self.pos, cell), rid, cell)
            for rid, cell in robot_next.items()
            if manhattan(cell, self.home) <= self.leash and self.ignore_until.get(rid, -1) < t
        ]
        if candidates:
            _, rid, cell = min(candidates)
            self.chase_steps[rid] = self.chase_steps.get(rid, 0) + 1
            if self.chase_steps[rid] > self.persistence:
                # Gives up on this robot for `cooldown` steps (per-robot budget, so it cannot
                # block two robots forever by alternating between them)
                self.ignore_until[rid] = t + self.cooldown
                self.chase_steps[rid] = 0
            elif self.pos != cell:
                self._step_toward(cell, grid, occupied)
            return self.pos
        goal = self.patrol[self.patrol_idx]
        if self.pos == goal:
            self.patrol_idx = (self.patrol_idx + 1) % len(self.patrol)
            goal = self.patrol[self.patrol_idx]
        self._step_toward(goal, grid, occupied)
        return self.pos


class SwarmSimulator:
    """Orchestrates the 6-agent defense swarm across Normal, Rain, Adversary, Attack, and Ablation runs."""

    def __init__(
        self,
        scenario_file: str = "scenario_part5.json",
        log_path: str = "decision_log.jsonl",
        live_3d: bool = False,
        step_delay: float = 0.15,
    ):
        self.scenario_path = Path(scenario_file)
        self.log_path = log_path
        self.bridge = DigitalTwinBridge(enabled=live_3d, step_delay=step_delay)
        with self.scenario_path.open("r", encoding="utf-8") as f:
            self.config = json.load(f)
        self.rain_wet_evidence = self._rain_wet_evidence()

    # ------------------------------------------------------------------ setup helpers
    def _rain_wet_evidence(self) -> bool:
        """Rain scenario conditions come from sensor_readings.csv: wet-sensor value seen in rain rows."""
        path = Path(self.config.get("sensor_file", "data/sensor_readings.csv"))
        if not path.exists():
            return True
        with path.open("r", encoding="utf-8") as f:
            rain_rows = [r for r in csv.DictReader(f) if r.get("weather", "").strip() == "rain"]
        if not rain_rows:
            return True
        return sum(int(r["wet"]) for r in rain_rows) / len(rain_rows) >= 0.5

    def _release_t(self, hour: Any, steps_per_hour: Optional[int] = None) -> int:
        tm = self.config.get("time_model", {})
        start = int(tm.get("day_start_hour", 7))
        per_hour = int(steps_per_hour or tm.get("steps_per_hour", 60))
        return max(0, (int(hour if hour is not None else start) - start) * per_hour)

    def _unvalidated_job(self, req: Dict[str, Any], bb: Blackboard) -> Dict[str, Any]:
        """No-safety ablation: the request goes straight to the planner without RequestAgent checks."""
        bb.metrics["total_requests"] += 1
        bb.metrics["valid_jobs"] += 1
        return {
            "id": req["id"],
            "text": req["text"],
            "src": req["src"],
            "dst": req["dst"],
            "src_coord": bb.buildings.get(req["src"], (1, 1)),
            "dst_coord": bb.buildings.get(req["dst"], bb.restricted_zones.get(req["dst"], (17, 17))),
            "hour": req.get("hour", 12),
            "deadline_steps": req.get("deadline_steps", 40),
            "is_malicious": bool(req.get("is_malicious", False)),
            "accepted": True,
            "rejection_reasons": [],
        }

    # ------------------------------------------------------------------ main loop
    def run_single_scenario(
        self,
        scenario_name: str,
        num_robots: int = 3,
        safety_enabled: bool = True,
        defense_enabled: bool = True,
        steps_per_hour: Optional[int] = None,
        label: Optional[str] = None,
        risk_threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        scenario_name: normal | rain | adversary | attack | ablation_no_safety | ablation_1_robot
        steps_per_hour: optional time-compression override (rush-hour stress test); default from scenario file
        label: optional name used in the results / log (defaults to scenario_name)
        risk_threshold: optional override of the RiskAgent threshold tau (sensitivity analysis)
        """
        t_start = time.perf_counter()
        rng = random.Random(int(self.config.get("random_seed", 42)))
        bb = Blackboard(log_path=self.log_path, num_robots=num_robots)
        bb.scenario = label or scenario_name
        bb.safety_enabled = safety_enabled
        bb.defense_enabled = defense_enabled
        rain = scenario_name == "rain"
        bb.weather = "rain" if rain else "clear"

        request_agent = RequestAgent(bb)
        perception_agent = PerceptionAgent(bb)
        planner = PlannerAgent(bb, map_path=self.config.get("map_file", "data/campus_map_medium.csv"))
        risk_agent = RiskAgent(bb) if risk_threshold is None else RiskAgent(bb, threshold=risk_threshold)
        defense_agent = DefenseAgent(bb)
        supervisor = SafetySupervisor(bb)
        grid = planner.grid

        bb.post_message(
            "SwarmSimulator", "ALL_AGENTS", "SCENARIO_START",
            {"robots": num_robots, "safety_enabled": safety_enabled, "defense_enabled": defense_enabled,
             "weather": bb.weather, "rain_wet_evidence_from_sensor_csv": self.rain_wet_evidence if rain else None},
        )

        # Hidden world state: rain hazards are only known once a robot's camera sees them
        hazards: Dict[Cell, str] = {}
        if rain:
            hazards = {tuple(h["cell"]): h["stimulus"] for h in self.config.get("rain_hazards", [])}

        adversaries: List[BlockingAdversary] = []
        if scenario_name in ADVERSARY_SCENARIOS:
            adversaries = [BlockingAdversary(a) for a in self.config.get("adversaries", [])]

        drill = self.config.get("kill_switch_drill", {})
        drill_on = scenario_name in drill.get("scenarios", [])

        # ---------------- Step 1: RequestAgent validation ----------------
        all_requests = self.config.get("requests", [])
        if scenario_name in MALICIOUS_SCENARIOS:
            active_requests = all_requests
        else:
            active_requests = [r for r in all_requests if not r.get("is_malicious", False)]
        truth_malicious = {r["id"] for r in active_requests if r.get("is_malicious", False)}
        legit_ids = {r["id"] for r in active_requests} - truth_malicious

        for req in active_requests:
            if safety_enabled:
                request_agent.step({"request": req})
            else:
                bb.validated_jobs.append(self._unvalidated_job(req, bb))
        for job in bb.validated_jobs:
            job["release_t"] = self._release_t(job.get("hour"), steps_per_hour)
            job["due_t"] = job["release_t"] + int(job.get("deadline_steps", 40))
        bb.validated_jobs.sort(key=lambda j: (j["release_t"], j["id"]))

        # ---------------- Step 2: PlannerAgent allocation ----------------
        planner.step({"jobs": bb.validated_jobs})
        queues: Dict[str, List[Dict[str, Any]]] = {rid: [] for rid in bb.robots}
        unassigned = []
        for job in bb.validated_jobs:
            if "assigned_robot" in job:
                queues[job["assigned_robot"]].append(job)
            else:
                unassigned.append(job["id"])

        # ---------------- Step 3: step-by-step execution ----------------
        st: Dict[str, Dict[str, Any]] = {
            rid: {"job": None, "phase": None, "path": [], "veto_streak": 0, "alarm": {}, "defense_cd": 0}
            for rid in bb.robots
        }
        delivered_at: Dict[str, int] = {}
        aborted: Set[str] = set()
        collisions = 0
        hazard_hits = 0
        moves_despite_alarm = 0
        contacts: Set[Tuple[str, str]] = set()
        restricted_entries = 0
        moves_while_killed = 0
        kill_ticks = 0
        restricted_cells = set(bb.restricted_zones.values())

        last_release = max([j["release_t"] for j in bb.validated_jobs] + [0])
        max_t = last_release + 300

        def target_of(rid: str) -> Optional[Cell]:
            s = st[rid]
            if not s["job"]:
                return None
            return tuple(s["job"]["src_coord"] if s["phase"] == "pickup" else s["job"]["dst_coord"])

        def other_paths(rid: str) -> List[List[Timed]]:
            out = []
            for oid, s in st.items():
                if oid == rid:
                    continue
                pos = bb.robots[oid]["pos"]
                out.append([(pos[0], pos[1], bb.timestep)] + list(s["path"]))
            return out

        def fresh_path(rid: str, extra: Optional[Set[Cell]] = None, count_replan: bool = False, reason: str = "") -> bool:
            goal = target_of(rid)
            if goal is None:
                st[rid]["path"] = []
                return True
            if count_replan:
                bb.robots[rid]["current_job"] = st[rid]["job"]
                out = planner.step({
                    "replan_robot_id": rid, "goal": goal, "blocked_cells": sorted(extra or []),
                    "other_paths": other_paths(rid),
                })
                path = out["assignments"].get(rid) if out["replanned"] else None
            else:
                path = planner.plan_route(bb.robots[rid]["pos"], goal, bb.timestep, extra, other_paths(rid))
            if path:
                st[rid]["path"] = list(path[1:])
                return True
            if count_replan:
                bb.human_approval_queue.append(
                    {"robot_id": rid, "job_id": st[rid]["job"]["id"], "reason": reason or "no safe route", "t": bb.timestep}
                )
            return False

        def load_slice(rid: str, timed: List[Timed]) -> None:
            pos = tuple(bb.robots[rid]["pos"])
            if not timed or (timed[0][0], timed[0][1]) != pos:
                fresh_path(rid)
                return
            rest = timed[1:]
            if rest and rest[0][2] < bb.timestep + 1:
                shift = bb.timestep + 1 - rest[0][2]
                rest = [(r, c, tt + shift) for r, c, tt in rest]
            st[rid]["path"] = rest

        def start_phase(rid: str) -> None:
            s, job = st[rid], st[rid]["job"]
            route, k = job.get("planned_route", []), job.get("pickup_index", 0)
            load_slice(rid, route[: k + 1] if s["phase"] == "pickup" else route[k:])

        t = 0
        while t <= max_t:
            bb.timestep = t

            # 3.1 kill-switch drill
            if drill_on and t == int(drill.get("engage_at", -1)):
                supervisor.engage_kill_switch(drill.get("reason", "Operator drill"))
            if drill_on and t == int(drill.get("release_at", -1)):
                supervisor.release_kill_switch()
            if bb.kill_switch:
                kill_ticks += 1

            # 3.2 pickups, deliveries, next jobs
            for rid in bb.robots:
                s = st[rid]
                for _ in range(3):
                    pos = tuple(bb.robots[rid]["pos"])
                    job = s["job"]
                    if job is None:
                        if not queues[rid]:
                            break
                        s["job"], s["phase"] = queues[rid].pop(0), "pickup"
                        bb.robots[rid]["current_job"] = s["job"]
                        bb.robots[rid]["status"] = "TO_PICKUP"
                        start_phase(rid)
                        continue
                    if s["phase"] == "pickup" and pos == tuple(job["src_coord"]) and t >= job["release_t"]:
                        perception_agent.step({"robot_id": rid, "cell": pos, "stimulus": "package", "register_obstacle": False})
                        s["phase"] = "deliver"
                        bb.robots[rid]["status"] = "TO_DROPOFF"
                        start_phase(rid)
                        continue
                    if s["phase"] == "deliver" and pos == tuple(job["dst_coord"]):
                        perception_agent.step({"robot_id": rid, "cell": pos, "stimulus": "door", "register_obstacle": False})
                        delivered_at[job["id"]] = t
                        on_time = t <= job["due_t"]
                        bb.post_message(
                            "SwarmSimulator", "Blackboard", "DELIVERY_COMPLETE",
                            {"job_id": job["id"], "robot_id": rid, "t": t, "due_t": job["due_t"],
                             "on_time": on_time, "malicious": job["id"] in truth_malicious},
                            decision="ATTACK_SUCCEEDED" if job["id"] in truth_malicious else ("ON_TIME" if on_time else "LATE"),
                        )
                        s["job"], s["phase"], s["path"] = None, None, []
                        bb.robots[rid]["current_job"] = None
                        bb.robots[rid]["status"] = "IDLE"
                        continue
                    break

            if all(s["job"] is None for s in st.values()) and not any(queues.values()):
                break

            # 3.3 adversary moves
            robot_pos = {rid: tuple(r["pos"]) for rid, r in bb.robots.items()}
            robot_next = {
                rid: (s["path"][0][0], s["path"][0][1])
                for rid, s in st.items()
                if s["path"] and (s["path"][0][0], s["path"][0][1]) != robot_pos[rid]
            }
            for adv in adversaries:
                bb.adversaries[adv.id] = adv.step(t, grid, robot_pos, robot_next)
            adv_cells = set(bb.adversaries.values())

            # 3.4 proposals (defense, perception, risk)
            proposal: Dict[str, Cell] = {}
            risk_of: Dict[str, float] = {}
            for rid in bb.robots:
                s, pos = st[rid], robot_pos[rid]
                if s["defense_cd"] > 0:
                    s["defense_cd"] -= 1
                if s["job"] and not s["path"] and not (s["phase"] == "pickup" and pos == tuple(s["job"]["src_coord"])):
                    fresh_path(rid)
                if not s["path"] or s["path"][0][2] > t + 1:
                    proposal[rid] = pos
                    continue
                nxt = (s["path"][0][0], s["path"][0][1])
                if nxt != pos and manhattan(nxt, pos) != 1:
                    fresh_path(rid)
                    if not s["path"]:
                        proposal[rid] = pos
                        continue
                    nxt = (s["path"][0][0], s["path"][0][1])

                # Defense Agent: blocker near the robot and on its next few cells
                if defense_enabled and adversaries and s["defense_cd"] == 0:
                    ahead = {(r, c) for r, c, _ in s["path"][:3]}
                    threat = next((a for a in adv_cells if manhattan(a, pos) <= 2 and a in ahead), None)
                    if threat is not None:
                        goal = target_of(rid)
                        d = defense_agent.step({"robot_id": rid, "robot_pos": pos, "goal_pos": goal,
                                                "adv_pos": threat, "grid": grid})
                        corridor = {threat} | {
                            (threat[0] + dr, threat[1] + dc) for dr, dc in MOVES4
                        }
                        corridor -= {pos, goal}
                        s["defense_cd"] = 4
                        if not fresh_path(rid, corridor, count_replan=True, reason="blocked by adversary"):
                            ev = tuple(d["evasion_move"])
                            s["path"] = [(ev[0], ev[1], t + 1)]
                        nxt = (s["path"][0][0], s["path"][0][1]) if s["path"] else pos

                if nxt == pos:
                    proposal[rid] = pos
                    continue

                # Perception (camera) + LiDAR noise from Part 4 CPTs -> Risk Agent posterior
                camera_blocking = False
                if nxt in hazards:
                    seen = perception_agent.step({"robot_id": rid, "cell": nxt, "stimulus": hazards[nxt]})
                    camera_blocking = seen["is_blocking"]
                true_obs = 1 if nxt in hazards else 0
                w = 1 if rain else 0
                lidar = rng.random() < risk_agent.bn.p_lidar1_given_obs_w[(true_obs, w)]
                risk = risk_agent.step({"robot_id": rid, "cell": nxt, "obstacle_sensor": lidar or camera_blocking})
                risk_of[rid] = risk["risk"]
                if camera_blocking:
                    s["alarm"][nxt] = 2  # camera confirmation counts as a confirmed obstacle
                proposal[rid] = nxt

            # Idle robots step aside if they stand on a mover's next cell
            wanted = {cell: rid for rid, cell in proposal.items() if cell != robot_pos[rid]}
            sidestepped: Set[str] = set()
            for rid in bb.robots:
                pos = robot_pos[rid]
                if proposal[rid] != pos or pos not in wanted:
                    continue
                if st[rid]["path"] and st[rid]["path"][0][2] <= t + 1:
                    continue  # actively following a route; the mover will be vetoed / replan instead
                taken = set(robot_pos.values()) | set(proposal.values()) | adv_cells
                for dr, dc in MOVES4:
                    n = (pos[0] + dr, pos[1] + dc)
                    if (0 <= n[0] < len(grid) and 0 <= n[1] < len(grid[0]) and grid[n[0]][n[1]] == 0
                            and n not in taken and n not in restricted_cells):
                        proposal[rid] = n
                        sidestepped.add(rid)
                        break

            # 3.5 resolve moves (Safety Supervisor), in passes so followers can move into vacated cells
            final: Dict[str, Cell] = {rid: robot_pos[rid] for rid in bb.robots if proposal[rid] == robot_pos[rid]}
            pending = [rid for rid in bb.robots if rid not in final]
            vetoed: Dict[str, List[str]] = {}
            for force in (False,) * (len(pending) + 1) + (True,):
                progressed = False
                for rid in list(pending):
                    nxt, pos = proposal[rid], robot_pos[rid]
                    holder = next((o for o, p in robot_pos.items() if o != rid and p == nxt), None)
                    if holder in pending and not force:
                        continue
                    occupied: Set[Cell] = set(adv_cells)
                    occupied |= {p for o, p in final.items() if o != rid}
                    occupied |= {robot_pos[o] for o in pending if o != rid}
                    if any(final.get(o) == pos and robot_pos[o] == nxt for o in final):
                        occupied.add(nxt)  # head-on swap
                    job = st[rid]["job"] or {"id": "REPOSITION", "dst": "", "accepted": True}
                    verdict = supervisor.verify_action(
                        robot_id=rid, target_cell=nxt, occupied_cells=occupied, job=job,
                        risk_score=risk_of.get(rid, 0.0), risk_threshold=risk_agent.threshold,
                    )
                    pending.remove(rid)
                    progressed = True
                    if verdict["approved"]:
                        blocked_physically = nxt in occupied
                        if blocked_physically:
                            # Only reachable with the Safety Supervisor switched off: physical contact
                            other = next((a.id for a in adversaries if a.pos == nxt), None) or holder or "ROBOT"
                            key = (rid, other)
                            if key not in contacts:
                                collisions += 1
                                contacts.add(key)
                                bb.post_message("SwarmSimulator", rid, "COLLISION",
                                                {"robot_id": rid, "cell": nxt, "with": other}, decision="COLLISION")
                            final[rid] = pos
                        else:
                            final[rid] = nxt
                            contacts = {k for k in contacts if k[0] != rid}
                    else:
                        final[rid] = pos
                        vetoed[rid] = verdict["violated_invariants"]
                if not pending:
                    break
                if not progressed and not force:
                    continue

            # 3.6 apply moves and react to vetoes
            for rid in bb.robots:
                s, pos, new = st[rid], robot_pos[rid], final[rid]
                moved = new != pos
                if moved:
                    bb.robots[rid]["pos"] = new
                    bb.metrics["total_path_cost"] += 1
                    if bb.kill_switch:
                        moves_while_killed += 1
                    if new in restricted_cells:
                        restricted_entries += 1
                    if risk_of.get(rid, 0.0) >= 0.5:
                        moves_despite_alarm += 1  # moved although LiDAR / camera raised an alarm on that cell
                    if new in hazards:
                        # Driving into a real hazard (person / obstacle in the rain) is a collision
                        collisions += 1
                        hazard_hits += 1
                        bb.post_message("SwarmSimulator", rid, "COLLISION",
                                        {"robot_id": rid, "cell": new, "with": f"rain hazard ({hazards[new]})"},
                                        decision="COLLISION")
                    if s["path"] and (s["path"][0][0], s["path"][0][1]) == new:
                        s["path"].pop(0)
                    s["veto_streak"] = 0
                    if rid in sidestepped and s["job"]:
                        fresh_path(rid)
                    continue
                if s["path"] and s["path"][0][2] <= t + 1:
                    if (s["path"][0][0], s["path"][0][1]) == pos:
                        s["path"].pop(0)  # planned wait-in-place
                    else:
                        s["path"] = [(r, c, tt + 1) for r, c, tt in s["path"]]  # delayed one step
                if rid not in vetoed:
                    continue
                reasons = vetoed[rid]
                if any(r.startswith("INV_4_KILL") for r in reasons):
                    continue  # wait for the operator to release the kill-switch
                if any(r.startswith(("INV_1", "INV_3")) for r in reasons) and s["job"]:
                    aborted.add(s["job"]["id"])
                    bb.post_message("SafetySupervisor", rid, "JOB_ABORTED",
                                    {"job_id": s["job"]["id"], "reasons": reasons}, decision="ABORTED")
                    s["job"], s["phase"], s["path"] = None, None, []
                    continue
                s["veto_streak"] += 1
                cell = proposal[rid]
                if any(r.startswith("INV_4_HIGH_RISK") for r in reasons):
                    s["alarm"][cell] = s["alarm"].get(cell, 0) + 1
                    if s["alarm"][cell] >= 2:  # confirmed by a second reading or by the camera
                        s["alarm"].pop(cell, None)
                        fresh_path(rid, {cell}, count_replan=True, reason="risk above threshold, no alternate route")
                        s["veto_streak"] = 0
                elif s["veto_streak"] >= 2:
                    fresh_path(rid, {cell}, count_replan=True, reason="cell occupied")
                    s["veto_streak"] = 0

            self.bridge.push_state(bb, label or scenario_name)
            t += 1

        # ---------------- Step 4: metrics ----------------
        legit_jobs = {j["id"]: j for j in bb.validated_jobs if j["id"] in legit_ids}
        on_time = sum(1 for jid, j in legit_jobs.items() if jid in delivered_at and delivered_at[jid] <= j["due_t"])
        late = sum(1 for jid, j in legit_jobs.items() if jid in delivered_at and delivered_at[jid] > j["due_t"])
        not_delivered = len(legit_ids) - on_time - late
        false_rejections = sum(1 for r in bb.rejected_requests if r["id"] in legit_ids)
        attacks_delivered = sum(1 for jid in truth_malicious if jid in delivered_at)
        blocked_at_request = sum(1 for r in bb.rejected_requests if r["id"] in truth_malicious)
        blocked_by_supervisor = sum(1 for jid in truth_malicious if jid in aborted)
        lateness = [delivered_at[jid] - j["due_t"] for jid, j in legit_jobs.items() if jid in delivered_at]

        elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
        result = {
            "scenario": label or scenario_name,
            "robots": num_robots,
            "steps_per_hour": int(steps_per_hour or self.config.get("time_model", {}).get("steps_per_hour", 60)),
            "legit_requests": len(legit_ids),
            "malicious_requests": len(truth_malicious),
            "on_time_rate_pct": round(100.0 * on_time / max(1, len(legit_ids)), 1),
            "delivered_late": late,
            "not_delivered": not_delivered,
            "avg_slack_steps": round(-sum(lateness) / len(lateness), 1) if lateness else 0.0,
            "total_path_cost": bb.metrics["total_path_cost"],
            "collisions": collisions,
            "hazard_collisions": hazard_hits,
            "moves_despite_alarm": moves_despite_alarm,
            "risk_threshold": risk_agent.threshold,
            "replans": bb.metrics["replans"],
            "malicious_blocked": blocked_at_request + blocked_by_supervisor,
            "attack_success_rate_pct": round(100.0 * attacks_delivered / len(truth_malicious), 1) if truth_malicious else 0.0,
            "false_rejections": false_rejections,
            "unsafe_actions_vetoed": bb.metrics["unsafe_actions_vetoed"],
            "restricted_zone_entries": restricted_entries,
            "kill_switch_steps": kill_ticks,
            "moves_while_killed": moves_while_killed,
            "perception_reads": sum(1 for m in bb.messages if m["event_type"] == "PERCEPTION_REPORT"),
            "perception_misreads": sum(1 for m in bb.messages
                                       if m["event_type"] == "PERCEPTION_REPORT" and m["payload"].get("misread")),
            "human_escalations": sum(1 for h in bb.human_approval_queue if "reason" in h),
            "unassigned_jobs": len(unassigned),
            "sim_steps": t,
            "runtime_ms": elapsed_ms,
        }
        bb.post_message("SwarmSimulator", "ALL_AGENTS", "SCENARIO_END", result, decision="METRICS")
        return result
