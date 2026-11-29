"""
Agent 1: Planner Agent (Part 1 Integration — Space-Time A* Search & CSP Multi-Robot Scheduling)
Owner: Miguel Martinez (Part 1 Owner)
"""
import csv
import heapq
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from swarm.agents.base_agent import BaseAgent
from swarm.blackboard import Blackboard
from swarm.csp_schedule import verify_schedule_csp


class PlannerAgent(BaseAgent):
    """
    Plans multi-robot deliveries using a greedy nearest-available-robot auction for
    allocation, space-time A* for conflict-free routes, and the Part 1 CSP solver
    (MRV + backtracking with forward checking) to verify the time-slot schedule.
    """

    def __init__(self, blackboard: Blackboard, map_path: str = "data/campus_map_medium.csv"):
        super().__init__("PlannerAgent", blackboard)
        self.grid = self._load_map(map_path)
        self.rows = len(self.grid)
        self.cols = len(self.grid[0]) if self.rows > 0 else 0
        # Space-time reservation table: set of (r, c, t) and edge swaps (r1, c1, r2, c2, t)
        self.reservations: Set[Tuple[int, int, int]] = set()
        self.edge_reservations: Set[Tuple[int, int, int, int, int]] = set()

    def _load_map(self, map_path: str) -> List[List[int]]:
        path = Path(map_path)
        if not path.exists():
            return [[0] * 18 for _ in range(18)]
        with path.open("r", encoding="utf-8") as f:
            return [[int(cell.strip()) for cell in row] for row in csv.reader(f) if row]

    def clear_reservations(self) -> None:
        self.reservations.clear()
        self.edge_reservations.clear()

    def space_time_astar(
        self,
        start: Tuple[int, int],
        goal: Tuple[int, int],
        start_time: int = 0,
        blocked_cells: Optional[Set[Tuple[int, int]]] = None,
        max_steps: int = 400,
    ) -> Optional[List[Tuple[int, int, int]]]:
        """Find a conflict-free path [(r, c, t), ...] avoiding static walls, dynamic blocks, and other robots."""
        blocked = blocked_cells or set()
        if start in blocked or goal in blocked:
            pass  # allow stepping out of start if needed, but goal cannot be an impassable wall
        if not (0 <= goal[0] < self.rows and 0 <= goal[1] < self.cols) or self.grid[goal[0]][goal[1]] == 1:
            return None

        def heuristic(a: Tuple[int, int], b: Tuple[int, int]) -> int:
            return abs(a[0] - b[0]) + abs(a[1] - b[1])

        open_heap: List[Tuple[int, int, Tuple[int, int], int, List[Tuple[int, int, int]]]] = []
        h0 = heuristic(start, goal)
        heapq.heappush(open_heap, (h0, 0, start, start_time, [(start[0], start[1], start_time)]))
        visited: Set[Tuple[int, int, int]] = set()

        moves = [(0, 1), (1, 0), (0, -1), (-1, 0), (0, 0)]  # 4-neighbors + wait in place

        while open_heap:
            f, g, (r, c), t, path = heapq.heappop(open_heap)
            if (r, c) == goal:
                return path
            if g >= max_steps or (r, c, t) in visited:
                continue
            visited.add((r, c, t))

            nt = t + 1
            for dr, dc in moves:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < self.rows and 0 <= nc < self.cols):
                    continue
                if self.grid[nr][nc] == 1:
                    continue
                if (nr, nc) in blocked and (nr, nc) != goal:
                    continue
                # Space-time vertex conflict check
                if (nr, nc, nt) in self.reservations:
                    continue
                # Space-time edge swap conflict check
                if (nr, nc, r, c, nt) in self.edge_reservations:
                    continue

                new_g = g + 1
                new_f = new_g + heuristic((nr, nc), goal)
                heapq.heappush(
                    open_heap,
                    (new_f, new_g, (nr, nc), nt, path + [(nr, nc, nt)]),
                )
        return None

    def reserve_path(self, timed_path: List[Tuple[int, int, int]]) -> None:
        for i, (r, c, t) in enumerate(timed_path):
            self.reservations.add((r, c, t))
            if i > 0:
                pr, pc, _ = timed_path[i - 1]
                self.edge_reservations.add((pr, pc, r, c, t))

    def _base_blocked(self, goal: Optional[Tuple[int, int]] = None) -> Set[Tuple[int, int]]:
        """Cells no route may use: perceived obstacles, adversaries and restricted zones (goal excepted)."""
        blocked: Set[Tuple[int, int]] = set(tuple(c) for c in self.blackboard.dynamic_obstacles)
        blocked.update(tuple(p) for p in self.blackboard.adversaries.values())
        if self.blackboard.safety_enabled:
            # Restricted-zone map layer is supplied by the Safety Supervisor (off in the no-safety ablation)
            blocked.update(tuple(c) for c in self.blackboard.restricted_zones.values())
        if goal is not None:
            blocked.discard(tuple(goal))
        return blocked

    def plan_route(
        self,
        start: Tuple[int, int],
        goal: Tuple[int, int],
        start_time: int,
        extra_blocked: Optional[Set[Tuple[int, int]]] = None,
        other_paths: Optional[List[List[Tuple[int, int, int]]]] = None,
    ) -> Optional[List[Tuple[int, int, int]]]:
        """
        Plan one conflict-free leg against the *live* remaining paths of the other robots
        (prioritised planning): their (r, c, t) cells and edge swaps are reserved first.
        """
        saved = (set(self.reservations), set(self.edge_reservations))
        self.clear_reservations()
        for path in other_paths or []:
            self.reserve_path(path)
        blocked = self._base_blocked(goal)
        if extra_blocked:
            blocked.update(tuple(c) for c in extra_blocked)
            blocked.discard(tuple(goal))
        path = self.space_time_astar(tuple(start), tuple(goal), start_time=start_time, blocked_cells=blocked)
        self.reservations, self.edge_reservations = saved
        return path

    def step(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Input: {"jobs": list_of_validated_jobs}  -> batch allocation (greedy nearest-robot auction)
           or: {"replan_robot_id": str, "blocked_cells": list, "goal": optional (r, c),
                "other_paths": optional list of other robots' remaining timed paths}  -> replan
        Output: {"assignments": dict_of_robot_routes, "replanned": bool}
        """
        # ---- Dynamic replanning for a single blocked / risky robot ----
        replan_rid = input_data.get("replan_robot_id")
        if replan_rid and replan_rid in self.blackboard.robots:
            robot = self.blackboard.robots[replan_rid]
            job = robot.get("current_job")
            goal = input_data.get("goal") or (job["dst_coord"] if job else None)
            if goal is not None:
                goal = tuple(goal)
                extra = set(tuple(c) for c in input_data.get("blocked_cells", []))
                new_path = self.plan_route(
                    tuple(robot["pos"]),
                    goal,
                    start_time=self.blackboard.timestep,
                    extra_blocked=extra,
                    other_paths=input_data.get("other_paths"),
                )
                if new_path:
                    robot["route"] = new_path
                    self.blackboard.metrics["replans"] += 1
                    self.blackboard.post_message(
                        self.name,
                        replan_rid,
                        "REPLAN_ROUTE",
                        {
                            "robot_id": replan_rid,
                            "job_id": job["id"] if job else None,
                            "goal": goal,
                            "avoid_cells": sorted(extra),
                            "new_steps": len(new_path) - 1,
                        },
                        decision="REPLANNED",
                    )
                    return {"assignments": {replan_rid: new_path}, "replanned": True}
            self.blackboard.post_message(
                self.name,
                replan_rid,
                "REPLAN_ROUTE",
                {"robot_id": replan_rid, "goal": goal, "reason": "no conflict-free path found"},
                decision="REPLAN_FAILED",
            )
            return {"assignments": {}, "replanned": False}

        # ---- Batch allocation: greedy nearest-available-robot auction over the 3+ robot fleet ----
        # Bid for robot k on job j = (time k becomes free) + Manhattan(k's position, j's pickup).
        # The lowest bid wins; the winner's route is then planned with space-time A* against the
        # reservation table so that no two robots share a cell (or swap cells) at the same time step.
        jobs = input_data.get("jobs", [])
        assignments: Dict[str, List[Tuple[int, int, int]]] = {}
        robot_available_time: Dict[str, int] = {
            rid: self.blackboard.timestep for rid in self.blackboard.robots
        }
        robot_virtual_pos: Dict[str, Tuple[int, int]] = {
            rid: tuple(r["pos"]) for rid, r in self.blackboard.robots.items()
        }

        for job in jobs:
            src = tuple(job["src_coord"])
            dst = tuple(job["dst_coord"])
            release = int(job.get("release_t", 0))

            best_rid = min(
                self.blackboard.robots.keys(),
                key=lambda rid: (
                    max(robot_available_time[rid], release - abs(robot_virtual_pos[rid][0] - src[0])
                        - abs(robot_virtual_pos[rid][1] - src[1]))
                    + abs(robot_virtual_pos[rid][0] - src[0])
                    + abs(robot_virtual_pos[rid][1] - src[1]),
                    rid,
                ),
            )
            cur_pos = robot_virtual_pos[best_rid]
            # Leave just in time for the release instead of parking at the pickup for hours
            dist = abs(cur_pos[0] - src[0]) + abs(cur_pos[1] - src[1])
            t0 = max(robot_available_time[best_rid], release - dist)

            leg1 = self.space_time_astar(cur_pos, src, start_time=t0, blocked_cells=self._base_blocked(src))
            if not leg1:
                continue
            # Wait at the pickup until the package is released (the wait cells are reserved too)
            t_arrive = leg1[-1][2]
            waits = [(src[0], src[1], t) for t in range(t_arrive + 1, max(t_arrive, release) + 1)]
            t_pick = waits[-1][2] if waits else t_arrive
            leg2 = self.space_time_astar(src, dst, start_time=t_pick, blocked_cells=self._base_blocked(dst))
            if not leg2:
                continue

            full_path = leg1 + waits + leg2[1:]
            self.reserve_path(full_path)

            robot_available_time[best_rid] = full_path[-1][2]
            robot_virtual_pos[best_rid] = dst
            job["assigned_robot"] = best_rid
            job["planned_route"] = full_path
            job["pickup_index"] = len(leg1) - 1 + len(waits)
            job["planned_delivery_t"] = full_path[-1][2]
            assignments.setdefault(best_rid, []).extend(full_path)

            self.blackboard.post_message(
                self.name,
                best_rid,
                "JOB_ASSIGNED",
                {
                    "job_id": job["id"],
                    "robot_id": best_rid,
                    "src": job["src"],
                    "dst": job["dst"],
                    "release_t": release,
                    "planned_delivery_t": full_path[-1][2],
                    "path_cost": len(full_path) - 1 - len(waits),
                },
                decision="ALLOCATED",
            )

        allocated_jobs = [j for j in jobs if "assigned_robot" in j]
        csp_result = verify_schedule_csp(allocated_jobs)
        self.blackboard.post_message(
            self.name,
            "ALL",
            "CSP_SCHEDULE_CHECK",
            {
                "consistent": csp_result["consistent"],
                "num_jobs": len(allocated_jobs),
                "nodes": csp_result["nodes"],
                "backtracks": csp_result["backtracks"],
                "violations": csp_result["violations"],
            },
            decision="CSP_VALID" if csp_result["consistent"] else "CSP_CONFLICT",
        )

        return {"assignments": assignments, "replanned": False, "csp_check": csp_result}
