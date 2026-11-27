import os
import json
import time
from search import astar, greedy_best_first, manhattan, euclidean, octile
from csp_scheduler import backtrack, backtrack_fc

def resolve_path(relative_path):
    """Resolve file path across multiple common directory execution contexts."""
    candidates = [
        relative_path,
        os.path.join(os.path.dirname(__file__), relative_path),
        os.path.join(os.path.dirname(__file__), os.path.basename(relative_path)),
        os.path.basename(relative_path)
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return relative_path

def load_map(path):
    """Load grid map from CSV file. 0 = free, 1 = obstacle."""
    resolved = resolve_path(path)
    with open(resolved, "r", encoding="utf-8") as f:
        return [[int(x.strip()) for x in line.strip().split(',') if x.strip() != ''] for line in f if line.strip()]

def load_jobs(path):
    """Load jobs definition from JSON file."""
    resolved = resolve_path(path)
    with open(resolved, "r", encoding="utf-8") as f:
        return json.load(f)

def run_pipeline(map_path="data/maps/campus_map_small.csv", jobs_path="src/part1_agent_planning/sample_jobs.json", map_name="Small Map (12x12)"):
    print("=" * 80)
    print(f" CAMPUS AUTONOMOUS DELIVERY SYSTEM - PART 1 INTEGRATION PIPELINE")
    print(f" Environment Map: {map_name} | Path: {map_path}")
    print("=" * 80)

    grid = load_map(map_path)
    jobs = load_jobs(jobs_path)

    print(f"Loaded Map: {len(grid)} rows x {len(grid[0])} columns.")
    print(f"Loaded {len(jobs)} delivery requests.\n")

    # 1. State-Space Route Planning via A* Search
    print("-" * 80)
    print("STEP 1: A* HEURISTIC ROUTE PLANNING")
    print("-" * 80)
    print(f"{'Job ID':<10} | {'Resource':<12} | {'Start':<8} | {'Goal':<8} | {'Cost':<5} | {'Path Sample':<32}")
    print("-" * 80)

    for job in jobs:
        start = tuple(job["start"])
        goal = tuple(job["goal"])
        path, cost, stats = astar(grid, start, goal, heuristic=manhattan, return_stats=True)
        job["route_cost"] = cost
        job["route"] = path
        job["search_stats"] = stats

        path_repr = f"[{path[0]} -> ... -> {path[-1]}] (steps: {len(path)})" if path else "No Path Found"
        print(f"{job['id']:<10} | {job.get('resource_id', 'N/A'):<12} | {str(start):<8} | {str(goal):<8} | {cost:<5} | {path_repr:<32}")

    # 2. Constraint Satisfaction Problem (CSP) Scheduling
    print("\n" + "-" * 80)
    print("STEP 2: CONSTRAINT SATISFACTION PROBLEM (CSP) SCHEDULING")
    print("-" * 80)

    # Domains: Available delivery time slots (hours, e.g. 8am - 5pm)
    domains = {}
    for j in jobs:
        if "available_slots" in j:
            domains[j["id"]] = list(j["available_slots"])
        else:
            domains[j["id"]] = list(range(8, 18))

    # Binary Constraints: Jobs assigned to the same physical robot cannot share a time slot
    constraints = []
    def not_overlap(t1, t2):
        return t1 != t2

    # Group jobs by assigned resource
    resource_jobs = {}
    for j in jobs:
        r_id = j.get("resource_id", "Default_Robot")
        resource_jobs.setdefault(r_id, []).append(j["id"])

    # Generate pairwise constraints for jobs sharing the same resource
    for r_id, job_ids in resource_jobs.items():
        for i in range(len(job_ids)):
            for k in range(i + 1, len(job_ids)):
                j1, j2 = job_ids[i], job_ids[k]
                constraints.append(((j1, j2), not_overlap))

    print(f"CSP Variables: {list(domains.keys())}")
    print(f"Resource Groups: {resource_jobs}")
    print(f"Generated {len(constraints)} resource non-overlap constraints.")

    # Solve with standard Backtracking + MRV
    bt_stats = {"assignments": 0, "backtracks": 0}
    t0 = time.perf_counter()
    schedule_bt = backtrack({}, {k: list(v) for k, v in domains.items()}, constraints, stats=bt_stats)
    t_bt = (time.perf_counter() - t0) * 1000.0

    # Solve with Backtracking + MRV + Forward Checking
    fc_stats = {"assignments": 0, "backtracks": 0}
    t0 = time.perf_counter()
    schedule_fc = backtrack_fc({}, {k: list(v) for k, v in domains.items()}, constraints, stats=fc_stats)
    t_fc = (time.perf_counter() - t0) * 1000.0

    print("\nCSP Solver Performance Comparison:")
    print(f"  * Backtracking (MRV):       {bt_stats['assignments']} assignments, {bt_stats['backtracks']} backtracks, {t_bt:.3f} ms")
    print(f"  * Backtracking (MRV + FC):  {fc_stats['assignments']} assignments, {fc_stats['backtracks']} backtracks, {t_fc:.3f} ms")

    # 3. Final Integrated Delivery Plan
    print("\n" + "=" * 80)
    print("FINAL INTEGRATED DELIVERY PLAN (SEARCH + CSP SCHEDULE)")
    print("=" * 80)
    print(f"{'Time':<7} | {'Job ID':<10} | {'Resource':<12} | {'Cost':<5} | {'Package Type':<26} | {'Route'}")
    print("-" * 80)

    final_schedule = schedule_fc if schedule_fc else schedule_bt
    if final_schedule:
        # Sort jobs by assigned time slot
        sorted_jobs = sorted(jobs, key=lambda j: final_schedule[j["id"]])
        for j in sorted_jobs:
            slot = final_schedule[j["id"]]
            time_str = f"{slot:02d}:00"
            route_str = f"Len {len(j['route'])}: {j['route'][0]}..{j['route'][-1]}"
            print(f"{time_str:<7} | {j['id']:<10} | {j.get('resource_id', 'N/A'):<12} | {j['route_cost']:<5} | {j.get('package_type', 'Standard'):<26} | {route_str}")
    else:
        print("ERROR: No valid conflict-free schedule found!")

    print("=" * 80 + "\n")
    return jobs, final_schedule

def run_comparative_experiments():
    """Run rigorous comparative evaluation for the project report."""
    print("\n" + "#" * 80)
    print(" EXPERIMENTAL BENCHMARK: A* VS GREEDY BEST-FIRST & HEURISTIC COMPARISONS")
    print("#" * 80)

    grid_small = load_map("data/maps/campus_map_small.csv")
    grid_medium = load_map("data/maps/campus_map_medium.csv")
    jobs = load_jobs("src/part1_agent_planning/sample_jobs.json")

    heuristics = [
        ("Manhattan", manhattan),
        ("Euclidean", euclidean),
        ("Octile", octile)
    ]

    print("\n1. Algorithm Comparison across Delivery Jobs (Small Map):")
    print(f"{'Job ID':<10} | {'Algorithm':<18} | {'Heuristic':<11} | {'Cost':<6} | {'Expanded':<9} | {'Generated':<10} | {'Time (ms)':<9}")
    print("-" * 85)

    comparison_records = []
    for job in jobs:
        start = tuple(job["start"])
        goal = tuple(job["goal"])

        for h_name, h_func in heuristics:
            # A* Search
            _, cost_a, stats_a = astar(grid_small, start, goal, heuristic=h_func, return_stats=True)
            print(f"{job['id']:<10} | {'A*':<18} | {h_name:<11} | {cost_a:<6} | {stats_a['nodes_expanded']:<9} | {stats_a['nodes_generated']:<10} | {stats_a['runtime_ms']:<9.3f}")

            # Greedy Best-First Search
            _, cost_g, stats_g = greedy_best_first(grid_small, start, goal, heuristic=h_func, return_stats=True)
            print(f"{job['id']:<10} | {'Greedy Best-First':<18} | {h_name:<11} | {cost_g:<6} | {stats_g['nodes_expanded']:<9} | {stats_g['nodes_generated']:<10} | {stats_g['runtime_ms']:<9.3f}")

            comparison_records.append({
                "job_id": job["id"],
                "start": start,
                "goal": goal,
                "h_name": h_name,
                "astar": stats_a,
                "greedy": stats_g
            })

    print("-" * 85)
    return comparison_records

def main():
    # Execute pipeline on small map
    run_pipeline("data/maps/campus_map_small.csv", "src/part1_agent_planning/sample_jobs.json", "Campus Map Small (12x12)")

    # Execute pipeline on medium map
    run_pipeline("data/maps/campus_map_medium.csv", "src/part1_agent_planning/sample_jobs.json", "Campus Map Medium (18x18)")

    # Run research benchmark experiments
    run_comparative_experiments()

if __name__ == "__main__":
    main()
