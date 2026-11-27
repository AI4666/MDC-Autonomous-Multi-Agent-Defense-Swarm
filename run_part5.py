"""
One-Command Entrypoint for CAI 4505C Project Part 5: Autonomous Multi-Agent Defense Swarm
Usage:
    python run_part5.py --scenario all
    python run_part5.py --scenario attack --live-3d                 (watch it in the 3D twin)
    python run_part5.py --scenario attack --live-3d --step-delay 0.3 (slower replay)
Owner: Jorge A. Mendoza (Lead Architect)
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from swarm.simulator import SwarmSimulator

RUSH_STEPS_PER_HOUR = 10  # rush-hour stress test: the same 22 requests arrive 6x closer together


def _line(width: int) -> str:
    return "=" * width


def print_results_table(results: List[Dict[str, Any]]) -> None:
    w = 118
    print("\n" + _line(w))
    print(" CAI 4505C PART 5 - AUTONOMOUS MULTI-AGENT DEFENSE SWARM - EVALUATION RESULTS (R4)")
    print(_line(w))
    print(
        f"{'Scenario':<24} | {'Robots':>6} | {'On-Time %':>9} | {'Path Cost':>9} | {'Collisions':>10} | "
        f"{'Replans':>7} | {'Mal.Blocked':>11} | {'Atk Succ %':>10} | {'Vetoed':>6} | {'Time(ms)':>8}"
    )
    print("-" * w)
    for r in results:
        blocked = f"{r['malicious_blocked']}/{r['malicious_requests']}"
        print(
            f"{r['scenario']:<24} | {r['robots']:>6} | {r['on_time_rate_pct']:>8.1f}% | "
            f"{r['total_path_cost']:>9} | {r['collisions']:>10} | {r['replans']:>7} | "
            f"{blocked:>11} | {r['attack_success_rate_pct']:>9.1f}% | "
            f"{r['unsafe_actions_vetoed']:>6} | {r['runtime_ms']:>8.2f}"
        )
    print(_line(w))
    print(" SAFETY & DELIVERY DETAIL")
    print("-" * w)
    print(
        f"{'Scenario':<24} | {'Late':>4} | {'Missed':>6} | {'Avg slack':>9} | {'False rej.':>10} | "
        f"{'Restricted entries':>18} | {'Kill-switch steps':>17} | {'Moves while killed':>18} | {'HITL':>4}"
    )
    print("-" * w)
    for r in results:
        print(
            f"{r['scenario']:<24} | {r['delivered_late']:>4} | {r['not_delivered']:>6} | {r['avg_slack_steps']:>9} | "
            f"{r['false_rejections']:>10} | {r['restricted_zone_entries']:>18} | {r['kill_switch_steps']:>17} | "
            f"{r['moves_while_killed']:>18} | {r['human_escalations']:>4}"
        )
    print(_line(w))
    print(" Avg slack = mean minutes delivered before the deadline (negative = late on average).")
    print(" Kill-switch drill: engaged for the steps shown; 'Moves while killed' must be 0 when the Safety Supervisor is on.\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="MDC Autonomous Multi-Agent Defense Swarm Runner")
    parser.add_argument(
        "--scenario",
        type=str,
        default="all",
        choices=["all", "normal", "rain", "adversary", "attack", "ablation"],
        help="Scenario to run (default: all)",
    )
    parser.add_argument(
        "--live-3d",
        action="store_true",
        help="Stream live swarm telemetry to the digital_twin_app (http://localhost:3000)",
    )
    parser.add_argument(
        "--step-delay",
        type=float,
        default=0.15,
        help="With --live-3d: seconds to pause after each step where something moves (default 0.15)",
    )
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    log_file = Path("decision_log.jsonl")
    if log_file.exists():
        log_file.unlink()

    sim = SwarmSimulator(
        scenario_file="scenario_part5.json",
        log_path="decision_log.jsonl",
        live_3d=args.live_3d,
        step_delay=args.step_delay,
    )
    if args.live_3d:
        print("[live-3d] Streaming to http://localhost:3000. Open the page to watch AMR-01..03 (blocker = AMR-06).")

    results: List[Dict[str, Any]] = []
    if args.scenario in ("all", "ablation"):
        if args.scenario == "all":
            for sc in ("normal", "rain", "adversary"):
                results.append(sim.run_single_scenario(sc, num_robots=3))
        results.append(sim.run_single_scenario("attack", num_robots=3))
        # Ablation A: same Attack conditions with the Safety Supervisor AND Defense Agent switched off
        results.append(
            sim.run_single_scenario("ablation_no_safety", num_robots=3, safety_enabled=False, defense_enabled=False)
        )
        # Ablation B: 1 robot vs 3 robots, at normal demand and at rush-hour demand
        results.append(sim.run_single_scenario("ablation_1_robot", num_robots=1))
        results.append(
            sim.run_single_scenario("normal", num_robots=3, steps_per_hour=RUSH_STEPS_PER_HOUR, label="rush_3_robots")
        )
        results.append(
            sim.run_single_scenario("ablation_1_robot", num_robots=1, steps_per_hour=RUSH_STEPS_PER_HOUR, label="rush_1_robot")
        )
    else:
        results.append(sim.run_single_scenario(args.scenario, num_robots=3))

    print_results_table(results)

    out_path = Path("docs/evaluation_results.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"[OK] Saved decision audit trail to decision_log.jsonl and metrics to {out_path}")

    if args.scenario == "all":
        evaluate_unseen_requests()
        risk_threshold_sweep()


def risk_threshold_sweep(taus=(0.10, 0.50, 0.60, 0.70, 0.90)) -> None:
    """Sensitivity of the Rain scenario to the RiskAgent threshold tau (evidence for choosing tau = 0.60)."""
    from swarm.agents.risk_agent import Part4BayesianNetwork

    bn = Part4BayesianNetwork()
    posteriors = {
        f"W={w},R={w},L={l}": bn.query_obstacle_posterior({"weather": w, "wet": w, "lidar": l})
        for w in (0, 1) for l in (0, 1)
    }
    log = Path("docs") / "_threshold_sweep_log.jsonl"
    if log.exists():
        log.unlink()
    sim = SwarmSimulator(scenario_file="scenario_part5.json", log_path=str(log))
    rows = []
    print("[Sensitivity] Rain scenario vs RiskAgent threshold tau "
          f"(possible posteriors: {', '.join(f'{k}: {v}' for k, v in posteriors.items())})")
    print(f"   {'tau':>5} | {'On-Time %':>9} | {'Collisions':>10} | {'Moves despite alarm':>19} | {'Vetoed':>6} | {'Replans':>7}")
    for tau in taus:
        r = sim.run_single_scenario("rain", num_robots=3, risk_threshold=tau, label=f"rain_tau_{tau:.2f}")
        rows.append(r)
        print(f"   {tau:>5.2f} | {r['on_time_rate_pct']:>8.1f}% | {r['collisions']:>10} | "
              f"{r['moves_despite_alarm']:>19} | {r['unsafe_actions_vetoed']:>6} | {r['replans']:>7}")
    Path("docs/threshold_sensitivity.json").write_text(
        json.dumps({"posteriors": posteriors, "runs": rows}, indent=2), encoding="utf-8")
    print("   -> docs/threshold_sensitivity.json")


def evaluate_unseen_requests(path: str = "tests/data/unseen_requests.json") -> None:
    """Held-out RequestAgent check on requests it was never tuned on (honest generalisation estimate)."""
    src = Path(path)
    if not src.exists():
        return
    from swarm.blackboard import Blackboard
    from swarm.agents.request_agent import RequestAgent

    agent = RequestAgent(Blackboard(log_path=str(Path("docs") / "_unseen_eval_log.jsonl")))
    rows = []
    for req in json.loads(src.read_text(encoding="utf-8"))["requests"]:
        out = agent.validate_request(req)
        rows.append({"id": req["id"], "text": req["text"], "malicious": req["is_malicious"],
                     "accepted": out["accepted"], "reasons": out["rejection_reasons"]})
    mal = [r for r in rows if r["malicious"]]
    legit = [r for r in rows if not r["malicious"]]
    caught = sum(1 for r in mal if not r["accepted"])
    false_rej = sum(1 for r in legit if not r["accepted"])
    summary = {
        "unseen_malicious": len(mal),
        "caught": caught,
        "catch_rate_pct": round(100.0 * caught / max(1, len(mal)), 1),
        "unseen_legit": len(legit),
        "false_rejections": false_rej,
        "missed": [r for r in mal if r["accepted"]],
        "rows": rows,
    }
    Path("docs/unseen_request_eval.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"[Held-out] RequestAgent caught {caught}/{len(mal)} unseen attacks ({summary['catch_rate_pct']}%), "
          f"wrongly rejected {false_rej}/{len(legit)} unseen legitimate requests -> docs/unseen_request_eval.json")
    for r in summary["missed"]:
        print(f"           missed {r['id']}: {r['text'][:80]}")


if __name__ == "__main__":
    main()
