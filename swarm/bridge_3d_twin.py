"""
3D Digital Twin Bridge for the digital_twin_app (digital_twin_app/server.js)
Owner: Jorge A. Mendoza (Lead Architect & 3D Twin Lead)

Streams the simulation into the browser so it can be watched live:
  - swarm robots AMR-01..03 -> the twin's robots of the same id
  - the adversarial blocker   -> the twin's AMR-06 (labelled as the adversary)
  - the kill-switch            -> the twin's emergency stop (/api/swarm/kill-switch)
The 18x18 planning grid is mapped onto the 3D floor (LAB_BOUNDS in digital_twin_app/shared/lab_map.js).
Steps where nothing moves are skipped, and every frame that changes is followed by `step_delay`
seconds of sleep, so a whole scenario plays at a watchable speed.
"""
import json
import time
import urllib.request
from typing import Any, Dict, Optional, Tuple

from swarm.blackboard import Blackboard

# Must match LAB_BOUNDS in digital_twin_app/shared/lab_map.js (meters on the x/z floor plane)
LAB_BOUNDS = {"minX": -2.8, "maxX": 2.8, "minZ": -1.8, "maxZ": 1.8}
GRID_SIZE = 18
ADVERSARY_TWIN_ID = "AMR-06"


def grid_to_floor(cell: Tuple[int, int]) -> Tuple[float, float]:
    """Centre of grid cell (row, col) in floor meters (x from columns, z from rows)."""
    r, c = cell
    w = LAB_BOUNDS["maxX"] - LAB_BOUNDS["minX"]
    d = LAB_BOUNDS["maxZ"] - LAB_BOUNDS["minZ"]
    x = LAB_BOUNDS["minX"] + (c + 0.5) * w / GRID_SIZE
    z = LAB_BOUNDS["minZ"] + (r + 0.5) * d / GRID_SIZE
    return round(x, 3), round(z, 3)


class DigitalTwinBridge:
    """Streams live Blackboard robot positions, status and kill-switch state to the Three.js Digital Twin."""

    def __init__(self, base_url: str = "http://localhost:3000", enabled: bool = False, step_delay: float = 0.15):
        self.base_url = base_url.rstrip("/")
        self.enabled = enabled
        self.step_delay = max(0.0, step_delay)
        self._last_frame: Optional[str] = None
        self._last_kill: bool = False
        self._warned = False

    def _post(self, route: str, payload: Dict[str, Any]) -> bool:
        try:
            req = urllib.request.Request(
                f"{self.base_url}{route}",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=0.5) as resp:
                return resp.status == 200
        except Exception:
            if not self._warned:
                print(f"[live-3d] Could not reach {self.base_url}. Start it with: cd digital_twin_app && node server.js")
                self._warned = True
            return False

    def push_state(self, blackboard: Blackboard, scenario_name: str) -> bool:
        if not self.enabled:
            return False

        # Kill-switch changes are forwarded to the twin's emergency stop / release
        if blackboard.kill_switch != self._last_kill:
            self._last_kill = blackboard.kill_switch
            self._post("/api/swarm/kill-switch", {
                "active": blackboard.kill_switch,
                "reason": f"[{scenario_name}] Safety Supervisor kill-switch drill (INV-4)",
            })

        robots = []
        for rid, r in blackboard.robots.items():
            x, z = grid_to_floor(tuple(r["pos"]))
            job = r.get("current_job") or {}
            label = "HALTED (kill-switch)" if blackboard.kill_switch else r["status"]
            if job and not blackboard.kill_switch:
                label = f"{label} {job.get('id', '')}"
            robots.append({"id": rid, "x": x, "z": z, "status": f"[{scenario_name}] {label}",
                           "battery": r["battery"]})
        for aid, pos in blackboard.adversaries.items():
            x, z = grid_to_floor(tuple(pos))
            robots.append({"id": ADVERSARY_TWIN_ID, "x": x, "z": z, "status": f"[{scenario_name}] ADVERSARY {aid}"})

        frame = json.dumps([(b["id"], b["x"], b["z"], b["status"]) for b in robots])
        if frame == self._last_frame:
            return False  # nothing moved this step: skip it so idle minutes don't slow the replay
        self._last_frame = frame

        ok = self._post("/api/anylogic/update", {
            "source": f"Part 5 swarm: {scenario_name} t={blackboard.timestep}",
            "robots": robots,
        })
        if ok and self.step_delay:
            time.sleep(self.step_delay)
        return ok
