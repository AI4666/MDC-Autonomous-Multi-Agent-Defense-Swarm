"""
Part 1 CSP Schedule Verifier (MRV + Backtracking with Forward Checking)
Owner: Miguel Martinez (Part 1 Owner)

Ported from prior_parts/part1_search_csp/csp_scheduler.py to verify that
PlannerAgent's allocated (robot, start, end) time slots are conflict-free
and respect job release times.
"""
from typing import Any, Callable, Dict, List, Optional, Tuple

Slot = Tuple[str, int, int]
ConstraintFn = Callable[[Slot, Slot], bool]
BinaryConstraint = Tuple[Tuple[str, str], ConstraintFn]


def mrv_variable(domains: Dict[str, List[Slot]]) -> Optional[str]:
    """Select the unassigned variable with the fewest remaining valid domain values (MRV)."""
    if not domains:
        return None
    return min(domains, key=lambda var: len(domains[var]))


def consistent(
    var: str,
    val: Slot,
    assignment: Dict[str, Slot],
    constraints: List[BinaryConstraint],
) -> bool:
    """Check whether assigning var = val satisfies all binary constraints with assigned neighbors."""
    for (x, y), check in constraints:
        if var == x and y in assignment and not check(val, assignment[y]):
            return False
        if var == y and x in assignment and not check(assignment[x], val):
            return False
    return True


def forward_check(
    var: str,
    val: Slot,
    domains: Dict[str, List[Slot]],
    assignment: Dict[str, Slot],
    constraints: List[BinaryConstraint],
) -> Optional[Dict[str, List[Slot]]]:
    """Prune incompatible values from unassigned neighbor domains; return None on wipeout."""
    new_domains = {v: list(vals) for v, vals in domains.items()}
    new_domains[var] = [val]

    for (x, y), check in constraints:
        other: Optional[str] = None
        if x == var and y not in assignment:
            other = y
            filtered = [ov for ov in new_domains[other] if check(val, ov)]
        elif y == var and x not in assignment:
            other = x
            filtered = [ov for ov in new_domains[other] if check(ov, val)]
        else:
            continue

        if not filtered:
            return None
        new_domains[other] = filtered

    return new_domains


def backtrack_fc(
    assignment: Dict[str, Slot],
    domains: Dict[str, List[Slot]],
    constraints: List[BinaryConstraint],
    stats: Optional[Dict[str, int]] = None,
) -> Optional[Dict[str, Slot]]:
    """Backtracking search using MRV variable ordering and forward checking."""
    if stats is None:
        stats = {"assignments": 0, "backtracks": 0}

    if len(assignment) == len(domains):
        return assignment

    unassigned = {v: domains[v] for v in domains if v not in assignment}
    var = mrv_variable(unassigned)
    if var is None:
        return None

    for val in domains[var]:
        if consistent(var, val, assignment, constraints):
            assignment[var] = val
            stats["assignments"] += 1

            pruned_domains = forward_check(var, val, domains, assignment, constraints)
            if pruned_domains is not None:
                result = backtrack_fc(assignment, pruned_domains, constraints, stats)
                if result is not None:
                    return result

            assignment.pop(var)
            stats["backtracks"] += 1

    return None


def _slots_non_overlapping(slot_a: Slot, slot_b: Slot) -> bool:
    """Return True iff two (robot, start, end) slots do not overlap on the same robot."""
    robot_a, start_a, end_a = slot_a
    robot_b, start_b, end_b = slot_b
    if robot_a != robot_b:
        return True
    if start_a == end_a and start_b == end_b:
        return start_a != start_b
    return end_a <= start_b or end_b <= start_a


def _extract_job_slot(job: Dict[str, Any]) -> Tuple[Optional[Slot], int, int]:
    """Extract ((robot, start, end), pickup_t, release_t) from an allocated job dictionary."""
    robot = job.get("assigned_robot")
    release_t = int(job.get("release_t", 0))
    route = job.get("planned_route")

    if route:
        start_t = int(route[0][2])
        end_t = int(route[-1][2])
        pickup_idx = int(job.get("pickup_index", 0))
        pickup_idx = max(0, min(pickup_idx, len(route) - 1))
        pickup_t = int(route[pickup_idx][2])
    elif "start_t" in job and "end_t" in job:
        start_t = int(job["start_t"])
        end_t = int(job["end_t"])
        pickup_t = int(job.get("pickup_t", start_t))
    else:
        return None, 0, release_t

    if not robot:
        return None, pickup_t, release_t
    return (str(robot), start_t, end_t), pickup_t, release_t


def verify_schedule_csp(jobs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Build and solve a CSP verifying an allocated multi-robot schedule.

    Variables: job IDs.
    Values: (robot, start, end) slots.
    Constraints:
      1. No pickup occurs before the job's release_t (enforced on each job's domain).
      2. No robot holds two overlapping jobs (binary constraint on all job pairs).
    """
    domains: Dict[str, List[Slot]] = {}
    violations: List[str] = []
    job_ids: List[str] = []

    for job in jobs:
        jid = str(job["id"])
        job_ids.append(jid)
        slot, pickup_t, release_t = _extract_job_slot(job)
        if slot is None:
            domains[jid] = []
            violations.append(f"{jid}: missing robot assignment or route")
            continue
        if pickup_t < release_t:
            domains[jid] = []
            violations.append(f"{jid}: pickup_t ({pickup_t}) < release_t ({release_t})")
            continue
        domains[jid] = [slot]

    constraints: List[BinaryConstraint] = []
    for i in range(len(job_ids)):
        for k in range(i + 1, len(job_ids)):
            j1, j2 = job_ids[i], job_ids[k]
            constraints.append(((j1, j2), _slots_non_overlapping))
            s1 = domains[j1][0] if domains[j1] else None
            s2 = domains[j2][0] if domains[j2] else None
            if s1 is not None and s2 is not None and not _slots_non_overlapping(s1, s2):
                violations.append(f"{j1} {s1} overlaps {j2} {s2}")

    stats = {"assignments": 0, "backtracks": 0}
    solution = backtrack_fc({}, domains, constraints, stats=stats)

    return {
        "consistent": solution is not None,
        "assignment": solution,
        "nodes": stats["assignments"],
        "backtracks": stats["backtracks"],
        "violations": violations,
    }
