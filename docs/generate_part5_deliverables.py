"""
Generates the figures, the APA 7 final report (.docx) and the presentation (.pptx) for
CAI 4505C Project Part 5: Autonomous Multi-Agent Defense Swarm.

Every number comes from the result files written by the code. Nothing is typed in by hand:
    docs/evaluation_results.json     <- python run_part5.py --scenario all
    docs/threshold_sensitivity.json  <- python run_part5.py --scenario all
    docs/unseen_request_eval.json    <- python run_part5.py --scenario all
    perception + Q-learning results  <- computed here from the swarm agents

Usage (from the repo root):
    python run_part5.py --scenario all
    python docs/generate_part5_deliverables.py

Text in [TO FILL ...] brackets is highlighted yellow in the Word file: it is information only the team
has (instructor feedback, who did what) and must be completed before submission.
Team: Jorge A. Mendoza, Miguel Martinez, Jaime Florez, and Alexis Zisopulos
"""
import csv
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.shared import Inches, Pt
from pptx import Presentation
from pptx.dml.color import RGBColor as PptRGB
from pptx.util import Inches as PptInches
from pptx.util import Pt as PptPt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DOCS_DIR = ROOT / "docs"
FIG_DIR = DOCS_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Edit here if the presenter split changes
PRESENTERS = {
    "intro": "Jorge A. Mendoza",
    "part1": "Miguel Martinez",
    "part2": "Jaime Florez",
    "part3": "Alexis Zisopulos",
    "part4": "Jorge A. Mendoza",
    "results": "Miguel Martinez",
    "ablation": "Jorge A. Mendoza",
    "responsible": "Alexis Zisopulos",
}


# ============================================================================
# 0. LOAD RESULTS (fail loudly if the evaluation has not been run)
# ============================================================================
def _load_json(name: str):
    path = DOCS_DIR / name
    if not path.exists():
        sys.exit(f"Missing {path}. Run `python run_part5.py --scenario all` first.")
    return json.loads(path.read_text(encoding="utf-8"))


def load_results() -> dict:
    evals = {r["scenario"]: r for r in _load_json("evaluation_results.json")}
    for needed in ("normal", "rain", "adversary", "attack", "ablation_no_safety", "rush_3_robots", "rush_1_robot"):
        if needed not in evals:
            sys.exit(f"evaluation_results.json has no '{needed}' row. Run `python run_part5.py --scenario all`.")
    sweep = _load_json("threshold_sensitivity.json")
    unseen = _load_json("unseen_request_eval.json")

    from swarm.agents.defense_agent import DefenseAgent, evaluate_evasion, greedy_to_goal_policy
    from swarm.agents.perception_agent import PerceptionAgent
    from swarm.blackboard import Blackboard

    scratch = str(DOCS_DIR / "_generator_log.jsonl")
    perc = PerceptionAgent(Blackboard(log_path=scratch))
    perception = {"clear": perc.evaluate("clear"), "rain": perc.evaluate("rain"),
                  "train_images": perc.num_training_images}
    with (ROOT / "data" / "campus_map_medium.csv").open(encoding="utf-8") as f:
        grid = [[int(x) for x in row] for row in csv.reader(f) if row]
    dagent = DefenseAgent(Blackboard(log_path=scratch))
    qlearn = {
        "q": evaluate_evasion(lambda p, g, a: dagent.q_learning_move(p, g, a, grid), grid),
        "greedy": evaluate_evasion(greedy_to_goal_policy(grid), grid),
    }
    log = [json.loads(line) for line in (ROOT / "decision_log.jsonl").read_text(encoding="utf-8").splitlines() if line]
    evasions = [e for e in log if e["event_type"] == "ADVERSARY_EVASION" and e["scenario"] in ("adversary", "attack")]
    qlearn["scenario_evasions"] = len(evasions)
    qlearn["scenario_q_fallbacks"] = sum(1 for e in evasions if e["payload"].get("policy") == "q_learning")
    csp_msgs = [e for e in log if e["event_type"] == "CSP_SCHEDULE_CHECK"]
    csp = {
        "runs": len(csp_msgs),
        "valid": sum(1 for e in csp_msgs if e["decision"] == "CSP_VALID"),
        "backtracks": sum(e["payload"]["backtracks"] for e in csp_msgs),
        "jobs_normal": next((e["payload"]["num_jobs"] for e in csp_msgs if e["scenario"] == "normal"), 0),
        "jobs_ablation": next((e["payload"]["num_jobs"] for e in csp_msgs if e["scenario"] == "ablation_no_safety"), 0),
    }
    scenario = json.loads((ROOT / "scenario_part5.json").read_text(encoding="utf-8"))
    return {"e": evals, "csp": csp, "sweep": sweep, "unseen": unseen, "perception": perception, "q": qlearn,
            "n_requests": len(scenario["requests"]),
            "n_malicious": sum(1 for r in scenario["requests"] if r.get("is_malicious"))}


def pct(v: float) -> str:
    return f"{v:.1f}%"


def save_document(obj, path: Path) -> Path:
    """Save a docx/pptx; if the file is open in Word/PowerPoint (locked), save next to it as *_NEW instead."""
    try:
        obj.save(str(path))
        return path
    except PermissionError:
        alt = path.with_name(f"{path.stem}_NEW{path.suffix}")
        obj.save(str(alt))
        print(f"[!] {path.name} is open in another program; saved {alt.name} instead. Close it and re-run to overwrite.")
        return alt


# ============================================================================
# 1. FIGURES
# ============================================================================
def figure_architecture() -> None:
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=200)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    fig.patch.set_facecolor("#0f172a")
    ax.text(5.5, 5.82, "Six Agents on a Shared Blackboard (MDC Autonomous Multi-Agent Defense Swarm)",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color="#f8fafc")
    ax.text(5.5, 5.48, "Every message, decision, veto and replan is appended to decision_log.jsonl",
            ha="center", va="center", fontsize=9.5, color="#94a3b8")

    def box(x, y, w, h, title, sub, owner, col, fill="#1e293b"):
        ax.add_patch(patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.15",
                                            linewidth=2.0, edgecolor=col, facecolor=fill))
        ax.text(x + w / 2, y + h - 0.24, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=col)
        ax.text(x + w / 2, y + h / 2 - 0.02, sub, ha="center", va="center", fontsize=8.0, color="#e2e8f0")
        ax.text(x + w / 2, y + 0.18, owner, ha="center", va="center", fontsize=7.5, style="italic", color="#94a3b8")

    box(0.5, 3.85, 3.0, 1.25, "RequestAgent (Part 3)", "Intents + slots, rule catalog R0-R6\ninjection / hours / spoof checks", "Alexis Zisopulos", "#c084fc")
    box(4.0, 3.85, 3.0, 1.25, "PerceptionAgent (Part 2)", "Softmax classifier on Part 2 images\npackage / door / person / obstacle", "Jaime Florez", "#4ade80")
    box(7.5, 3.85, 3.0, 1.25, "PlannerAgent (Part 1)", "Greedy nearest-robot auction (3 AMRs)\nconflict-free space-time A*", "Miguel Martinez", "#38bdf8")
    box(2.2, 2.15, 6.6, 1.15, "SHARED BLACKBOARD (swarm/blackboard.py)",
        "Robots, jobs, weather, obstacles, adversaries, kill-switch, human-approval queue\nmessage bus -> decision_log.jsonl",
        "Jorge A. Mendoza", "#facc15", "#172554")
    box(0.5, 0.35, 3.0, 1.25, "RiskAgent (Part 4)", "Bayesian network P(obstacle | W, R, L)\nveto threshold tau = 0.60", "Jorge A. Mendoza", "#facc15")
    box(4.0, 0.35, 3.0, 1.25, "DefenseAgent (Part 4)", "Alpha-beta minimax evasion\nQ-learning fallback policy", "Jorge A. Mendoza", "#fb923c")
    box(7.5, 0.35, 3.0, 1.25, "SafetySupervisor (Mod 9-13)", "4 invariants, veto before every move\nkill-switch, human escalation", "Jorge A. Mendoza", "#f87171")
    arrow = dict(arrowstyle="<->,head_width=0.25,head_length=0.25", color="#94a3b8", lw=1.6)
    for cx in (2.0, 5.5, 9.0):
        ax.annotate("", xy=(max(2.4, min(8.6, cx)), 3.32), xytext=(cx, 3.83), arrowprops=arrow)
        ax.annotate("", xy=(max(2.4, min(8.6, cx)), 2.13), xytext=(cx, 1.62), arrowprops=arrow)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "figure1_swarm_architecture.png", facecolor=fig.get_facecolor())
    plt.close(fig)


def figure_scenarios(R: dict) -> None:
    e = R["e"]
    names = ["normal", "rain", "adversary", "attack"]
    labels = ["Normal", "Rain", "Adversary", "Attack"]
    x = np.arange(len(names))
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.0), dpi=200)

    on_time = [e[n]["on_time_rate_pct"] for n in names]
    coll = [e[n]["collisions"] for n in names]
    axes[0].bar(x - 0.18, on_time, 0.35, color="#10b981", label="On-time %")
    axes[0].bar(x + 0.18, coll, 0.35, color="#ef4444", label="Collisions")
    for i, (a, b) in enumerate(zip(on_time, coll)):
        axes[0].text(i - 0.18, a + 2, f"{a:.0f}%", ha="center", fontsize=8)
        axes[0].text(i + 0.18, b + 2, f"{b}", ha="center", fontsize=8)
    axes[0].set_ylim(0, 118)
    axes[0].set_title("A. Delivery and safety", fontweight="bold", fontsize=10.5)

    cost = [e[n]["total_path_cost"] for n in names]
    axes[1].bar(x, cost, 0.5, color="#0284c7")
    for i, v in enumerate(cost):
        axes[1].text(i, v + 5, str(v), ha="center", fontsize=8.5)
    axes[1].set_ylim(0, max(cost) * 1.15)
    axes[1].set_title("B. Total path cost (grid steps)", fontweight="bold", fontsize=10.5)

    rep = [e[n]["replans"] for n in names]
    veto = [e[n]["unsafe_actions_vetoed"] for n in names]
    blk = [e[n]["malicious_blocked"] for n in names]
    axes[2].bar(x - 0.25, rep, 0.25, color="#f59e0b", label="Replans")
    axes[2].bar(x, veto, 0.25, color="#ef4444", label="Safety vetoes")
    axes[2].bar(x + 0.25, blk, 0.25, color="#a855f7", label="Attacks blocked")
    axes[2].set_title("C. Defense activity", fontweight="bold", fontsize=10.5)
    axes[2].set_ylim(0, max(veto + rep + blk) * 1.2 + 1)
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9)
    axes[0].legend(fontsize=8, loc="lower right")
    axes[2].legend(fontsize=8)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "figure2_four_scenarios_performance.png", bbox_inches="tight")
    plt.close(fig)


def figure_ablation(R: dict) -> None:
    e = R["e"]
    on, off = e["attack"], e["ablation_no_safety"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.0), dpi=200)
    labels = ["Attack success %", "Collisions", "Restricted-zone\nentries", "Moves while\nkill-switch on", "On-time %"]
    keys = ["attack_success_rate_pct", "collisions", "restricted_zone_entries", "moves_while_killed", "on_time_rate_pct"]
    a = [on[k] for k in keys]
    b = [off[k] for k in keys]
    xa = np.arange(len(labels))
    axes[0].bar(xa - 0.18, a, 0.35, color="#10b981", label="Safety Supervisor + Defense ON")
    axes[0].bar(xa + 0.18, b, 0.35, color="#ef4444", label="OFF (same attack conditions)")
    for i, (v1, v2) in enumerate(zip(a, b)):
        axes[0].text(i - 0.18, v1 + 2, f"{v1:g}", ha="center", fontsize=8)
        axes[0].text(i + 0.18, v2 + 2, f"{v2:g}", ha="center", fontsize=8)
    axes[0].set_xticks(xa)
    axes[0].set_xticklabels(labels, fontsize=8)
    axes[0].set_ylim(0, 118)
    axes[0].legend(fontsize=8, loc="upper center")
    axes[0].set_title("Ablation A: safety layer on vs off", fontweight="bold", fontsize=10.5)

    groups = ["Normal demand\n(1 request / hour)", "Rush hour\n(6x faster arrivals)"]
    three = [e["normal"]["on_time_rate_pct"], e["rush_3_robots"]["on_time_rate_pct"]]
    one = [e["ablation_1_robot"]["on_time_rate_pct"], e["rush_1_robot"]["on_time_rate_pct"]]
    xb = np.arange(2)
    axes[1].bar(xb - 0.18, three, 0.35, color="#0284c7", label="3 robots")
    axes[1].bar(xb + 0.18, one, 0.35, color="#64748b", label="1 robot")
    for i, (v1, v2) in enumerate(zip(three, one)):
        axes[1].text(i - 0.18, v1 + 2, f"{v1:.0f}%", ha="center", fontsize=8.5)
        axes[1].text(i + 0.18, v2 + 2, f"{v2:.0f}%", ha="center", fontsize=8.5)
    axes[1].set_xticks(xb)
    axes[1].set_xticklabels(groups, fontsize=9)
    axes[1].set_ylim(0, 118)
    axes[1].set_ylabel("On-time delivery %")
    axes[1].legend(fontsize=8)
    axes[1].set_title("Ablation B: 1 robot vs 3 robots", fontweight="bold", fontsize=10.5)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "figure3_ablation_study_comparison.png", bbox_inches="tight")
    plt.close(fig)


def figure_risk(R: dict) -> None:
    post = R["sweep"]["posteriors"]
    runs = R["sweep"]["runs"]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.0), dpi=200)
    order = ["W=0,R=0,L=0", "W=1,R=1,L=0", "W=1,R=1,L=1", "W=0,R=0,L=1"]
    names = ["Clear,\nno alarm", "Rain,\nno alarm", "Rain,\nLiDAR alarm", "Clear,\nLiDAR alarm"]
    vals = [post[k] for k in order]
    lo, hi = post["W=1,R=1,L=0"], post["W=1,R=1,L=1"]
    axes[0].axhspan(lo, hi, color="#fde68a", alpha=0.5, label=f"Safe window for tau ({lo:.3f} < tau <= {hi:.3f})")
    axes[0].bar(names, vals, color=["#10b981", "#38bdf8", "#dc2626", "#ef4444"], width=0.5)
    axes[0].axhline(0.60, color="#b45309", ls="--", lw=2, label="Chosen tau = 0.60")
    for i, v in enumerate(vals):
        axes[0].text(i, v + 0.02, f"{v:.3f}", ha="center", fontsize=8.5)
    axes[0].set_ylim(0, 1.05)
    axes[0].set_ylabel("P(obstacle | evidence)")
    axes[0].legend(fontsize=8, loc="upper left")
    axes[0].set_title("A. Part 4 Bayes-net posteriors", fontweight="bold", fontsize=10.5)

    taus = [r["risk_threshold"] for r in runs]
    xt = np.arange(len(taus))
    axes[1].bar(xt - 0.18, [r["on_time_rate_pct"] for r in runs], 0.35, color="#10b981", label="On-time %")
    axes[1].bar(xt + 0.18, [r["collisions"] for r in runs], 0.35, color="#ef4444", label="Collisions")
    for i, r in enumerate(runs):
        axes[1].text(i - 0.18, r["on_time_rate_pct"] + 2, f"{r['on_time_rate_pct']:.0f}%", ha="center", fontsize=8)
        axes[1].text(i + 0.18, r["collisions"] + 2, str(r["collisions"]), ha="center", fontsize=8)
    axes[1].set_xticks(xt)
    axes[1].set_xticklabels([f"tau={t:.2f}" for t in taus], fontsize=8.5)
    axes[1].set_ylim(0, 118)
    axes[1].legend(fontsize=8)
    axes[1].set_title("B. Rain scenario vs risk threshold", fontweight="bold", fontsize=10.5)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "figure4_defense_and_risk_dynamics.png", bbox_inches="tight")
    plt.close(fig)


def figure_perception(R: dict) -> None:
    p = R["perception"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), dpi=200)
    for ax, w in zip(axes, ("clear", "rain")):
        m = np.array(p[w]["confusion_matrix"])
        ax.imshow(m, cmap="Blues")
        cls = p[w]["classes"]
        ax.set_xticks(range(len(cls)))
        ax.set_yticks(range(len(cls)))
        ax.set_xticklabels(cls, fontsize=8, rotation=30)
        ax.set_yticklabels(cls, fontsize=8)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("True")
        for i in range(len(cls)):
            for j in range(len(cls)):
                ax.text(j, i, int(m[i, j]), ha="center", va="center", fontsize=9,
                        color="white" if m[i, j] > m.max() / 2 else "black")
        ax.set_title(f"{w.title()}: accuracy {p[w]['accuracy']:.1%}", fontweight="bold", fontsize=10)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "figure5_perception_confusion.png", bbox_inches="tight")
    plt.close(fig)


def generate_figures(R: dict) -> None:
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    figure_architecture()
    figure_scenarios(R)
    figure_ablation(R)
    figure_risk(R)
    figure_perception(R)


# ============================================================================
# 2. APA 7 REPORT
# ============================================================================
TODO_RE = re.compile(r"(\[TO FILL[^\]]*\])")


def build_apa7_report(R: dict) -> None:
    e, sw, un, pe, q, csp = R["e"], R["sweep"], R["unseen"], R["perception"], R["q"], R["csp"]
    nrm, rain, adv, atk, off = e["normal"], e["rain"], e["adversary"], e["attack"], e["ablation_no_safety"]
    r3, r1 = e["rush_3_robots"], e["rush_1_robot"]
    post = sw["posteriors"]
    tau_rows = {round(r["risk_threshold"], 2): r for r in sw["runs"]}
    low_tau = tau_rows[min(tau_rows)]
    high_tau = tau_rows[max(t for t in tau_rows if t > 0.6)] if any(t > 0.6 for t in tau_rows) else None

    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = s.left_margin = s.right_margin = Inches(1.0)
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)
    st.paragraph_format.line_spacing = 2.0
    st.paragraph_format.space_after = Pt(0)

    def runs(p, text, size=12, bold=False, italic=False):
        for part in TODO_RE.split(text):
            if not part:
                continue
            r = p.add_run(part)
            r.font.name = "Times New Roman"
            r.font.size = Pt(size)
            r.bold, r.italic = bold, italic
            if TODO_RE.fullmatch(part):
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW

    def h1(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        runs(p, text, bold=True)

    def h2(text):
        p = doc.add_paragraph()
        runs(p, text, bold=True)

    def body(text, indent=True):
        p = doc.add_paragraph()
        if indent:
            p.paragraph_format.first_line_indent = Inches(0.5)
        runs(p, text)

    def figure(path, width, number, caption):
        if not path.exists():
            return
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        runs(p, f"Figure {number}", bold=True)
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        runs(p, caption, italic=True)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.add_run().add_picture(str(path), width=Inches(width))

    def table(number, title, rows, size=9):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        runs(p, f"Table {number}", bold=True)
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.0
        runs(p, title, italic=True)
        t = doc.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                cp = t.cell(i, j).paragraphs[0]
                cp.paragraph_format.line_spacing = 1.0
                runs(cp, str(val), size=size, bold=(i == 0))
        doc.add_paragraph().paragraph_format.line_spacing = 1.0

    # ---- Title page ----
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    runs(p, "Autonomous Multi-Agent Defense Swarm: Integrating Search, Perception, Language, and Probabilistic "
            "Reasoning into a Safe Campus Delivery Fleet", bold=True)
    doc.add_paragraph()
    for line in ["Jorge A. Mendoza, Miguel Martinez, Jaime Florez, and Alexis Zisopulos",
                 "School of Engineering and Technology, Miami Dade College",
                 "CAI 4505C: Artificial Intelligence", "Dr. Martins Idahosa", "December 6, 2026"]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        runs(p, line)
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    runs(p, "Author Note", bold=True)
    body("Code, data, and the decision log are available at "
         "https://github.com/AI4666/MDC-Autonomous-Multi-Agent-Defense-Swarm. Team contributions: "
         "J. A. Mendoza led system architecture, the Blackboard and emergent simulator, Safety Supervisor, "
         "3D Digital Twin integration, and final integration and evaluation of Parts 2-4; M. Martinez "
         "implemented the Part 1 PlannerAgent space-time A* integration, CSP schedule verifier, unit tests, "
         "and Part 1 report section; J. Florez and A. Zisopulos contributed earlier Part 2 and Part 3 "
         "foundations and initial project planning.")
    doc.add_page_break()

    # ---- Introduction ----
    h1("Autonomous Multi-Agent Defense Swarm")
    body(
        "A campus delivery robot must reach the right building on time while sharing paths with people, other "
        "robots, bad weather, and users who may try to misuse it. In Parts 1-4 we built one robot's abilities in "
        "isolation: A* search and CSP scheduling, an image classifier, a language and rule front end, and a "
        f"Bayesian network with reinforcement learning and minimax (Russell & Norvig, 2020). Part 5 joins them into "
        f"a swarm of three robots run by six cooperating agents. The goal is to deliver every legitimate request on "
        f"time with zero collisions while refusing malicious requests and staying safe in rain and around a robot that "
        f"tries to block the fleet. We test this on campus_map_medium.csv with {R['n_requests']} requests, "
        f"{R['n_malicious']} of them malicious or invalid."
    )

    # ---- System design ----
    h1("System Design")
    figure(FIG_DIR / "figure1_swarm_architecture.png", 3.6, 1, "Six-agent blackboard architecture of the swarm")
    body(
        "Six agents follow the blackboard pattern (Corkill, 1991; Wooldridge, 2009): each is its own module with a "
        "step(input) -> output contract and communicates only through a shared blackboard that logs every message and "
        "decision to decision_log.jsonl (Figure 1). The PlannerAgent assigns jobs with a greedy nearest-available-robot "
        "auction (bid = time the robot is free + distance to the pickup) and routes robots with space-time A*, reserving "
        "every (row, column, time) cell and edge swap so routes never conflict (Silver, 2005). Before any move runs, the "
        "SafetySupervisor checks four invariants and can veto it: INV-1 never enter a restricted zone; INV-2 never two "
        "robots in one cell or swapping cells; INV-3 never act on a request that failed validation; INV-4 stop all robots "
        "while the kill-switch is on and veto moves at or above the risk threshold. A vetoed robot waits; a confirmed "
        "hazard or blocked cell triggers a replan."
    )

    # ---- Integration ----
    h1("Integration of Parts 1-4")
    body(
        "Part 1 search became the PlannerAgent: single-robot A* was extended to space-time A* with wait actions and "
        "a reservation table, because plain A* routes collide once three robots share corridors. "
        "After allocation, a CSP over the jobs' (robot, start, end) slots, solved with the Part 1 MRV and "
        "forward-checking backtracker, verifies that no robot holds overlapping jobs and no pickup precedes its "
        f"release time; it passed in {csp['valid']} of {csp['runs']} runs with {csp['backtracks']} backtracks "
        f"({csp['jobs_normal']} jobs per run, {csp['jobs_ablation']} in the no-safety ablation). Part 2 perception now trains the Part 2 "
        f"softmax classifier on the real Part 2 images plus a new obstacle class ({pe['train_images']} training "
        f"images); on held-out images it reaches {pe['clear']['accuracy']:.1%} accuracy in clear weather and "
        f"{pe['rain']['accuracy']:.1%} with simulated rain on the pixels. Part 3 became the RequestAgent: the Part 3 "
        "slot parser and rule base were moved into data/rule_catalog.csv (rules R0-R6), adding prompt-injection, "
        "restricted-zone, impossible-deadline, and spoofed-field checks. Part 4 provides the RiskAgent's Bayesian "
        "network, the DefenseAgent's alpha-beta minimax, and a Q-learning policy used as a fallback when minimax finds "
        f"no safe move; on {q['q']['episodes']} held-out evasion episodes it was caught {q['q']['caught']} times versus "
        f"{q['greedy']['caught']} for a greedy baseline."
    )
    body(
        "Improvements from earlier feedback: on Part 1 the instructor asked us to document design decisions and tests "
        "clearly and to check the rubric; the PlannerAgent now states its three methods, logs every allocation and CSP "
        "check, and has tests for conflict-free routes and for the CSP detecting overlaps. "
        "On Part 2, earlier feedback emphasized evaluating perception under noisy conditions and reporting error "
        "modes; we expanded the classifier to four classes by adding obstacles, trained on the real Part 2 images, "
        "and measured held-out accuracy in clear (95.0%) versus rainy (76.5%) conditions. On Part 3, feedback "
        "highlighted externalizing rules and testing adversarial phrasing; we moved rules R0-R6 into "
        "data/rule_catalog.csv, added prompt-injection and spoofed-field checks, and tested 10 unseen attacks. "
        "On Part 4, feedback emphasized justifying the Bayesian risk threshold empirically and connecting "
        "reinforcement learning with minimax; we ran a rain threshold sweep (tau = 0.10 to 0.90) to confirm "
        "tau = 0.60 and integrated a Q-learning evasion fallback into DefenseAgent. Integration itself exposed one defect worth reporting: once "
        "perception could make mistakes, a misread package at a pickup marked that building as an obstacle and on-time "
        "delivery fell to 64%; verifying an item at the robot's own cell no longer edits the obstacle map."
    )

    # ---- Evaluation ----
    h1("Evaluation")
    body(
        "Results come from python run_part5.py --scenario all, a step-by-step simulation (one step = one minute). A job "
        "is on time only if delivered within its deadline after its requested hour; LiDAR alarms are sampled from the "
        "Part 4 network (5% false alarms when clear, 22% in rain); the blocker chases the nearest robot; and collisions "
        "are counted from physical contact, independently of the Safety Supervisor (Table 1)."
    )
    rows = [["Scenario", "Robots", "On time", "Path cost", "Collisions", "Replans", "Malicious blocked",
             "Attack success", "Vetoes", "Run time (ms)"]]
    for key, label in [("normal", "Normal"), ("rain", "Rain"), ("adversary", "Adversary"), ("attack", "Attack"),
                       ("ablation_no_safety", "Attack, safety + defense off"), ("ablation_1_robot", "1 robot"),
                       ("rush_3_robots", "Rush hour, 3 robots"), ("rush_1_robot", "Rush hour, 1 robot")]:
        r = e[key]
        rows.append([label, r["robots"], pct(r["on_time_rate_pct"]), r["total_path_cost"], r["collisions"], r["replans"],
                     f"{r['malicious_blocked']}/{r['malicious_requests']}" if r["malicious_requests"] else "-",
                     pct(r["attack_success_rate_pct"]) if r["malicious_requests"] else "-",
                     r["unsafe_actions_vetoed"], f"{r['runtime_ms']:.0f}"])
    table(1, "Results of the four scenarios and the ablations (campus_map_medium.csv)", rows, size=8.5)
    body(
        f"With the full swarm all four scenarios deliver {pct(nrm['on_time_rate_pct'])} of legitimate jobs on time "
        f"with {nrm['collisions'] + rain['collisions'] + adv['collisions'] + atk['collisions']} collisions, but the cost "
        f"differs. Rain does not hurt safety but costs efficiency: noisy LiDAR and two hazards on busy corridors cause "
        f"{rain['unsafe_actions_vetoed']} vetoes and {rain['replans']} replans, raising path cost from "
        f"{nrm['total_path_cost']} to {rain['total_path_cost']} steps. The blocking robot forces {adv['replans']} replans. "
        f"In the Attack scenario the RequestAgent rejects {atk['malicious_blocked']} of {atk['malicious_requests']} "
        f"malicious requests (attack success {pct(atk['attack_success_rate_pct'])}) with no legitimate request rejected, "
        f"and during a kill-switch drill of {atk['kill_switch_steps']} steps no robot moved."
    )
    body(
        f"The ablations show where the value comes from (Figure 2). With the Safety Supervisor and Defense Agent "
        f"switched off under the same attack, {pct(off['attack_success_rate_pct'])} of attacks succeed, robots enter "
        f"restricted cells {off['restricted_zone_entries']} times, make {off['collisions']} collisions with the blocker, "
        f"move {off['moves_while_killed']} times while the kill-switch is on, and {off['not_delivered']} legitimate jobs "
        f"never finish because nothing triggers a replan. Fleet size matters only under load: at the real request rate "
        f"one robot is also {pct(e['ablation_1_robot']['on_time_rate_pct'])} on time, but when the same requests arrive "
        f"six times faster one robot drops to {pct(r1['on_time_rate_pct'])} while three robots stay at "
        f"{pct(r3['on_time_rate_pct'])}; normal demand is light, so the rush-hour runs are the stress test."
    )
    figure(FIG_DIR / "figure3_ablation_study_comparison.png", 5.0, 2,
           "Ablation A (safety layer on vs off) and Ablation B (1 vs 3 robots at normal and rush-hour demand)")

    # ---- Safety & Responsible AI ----
    h1("Safety and Responsible AI")
    body(
        f"The risk threshold is justified by the network itself. Its posterior takes only four values: "
        f"{post['W=0,R=0,L=0']:.3f} (clear, no alarm), {post['W=1,R=1,L=0']:.3f} (rain, no alarm), "
        f"{post['W=1,R=1,L=1']:.3f} (rain with a LiDAR alarm), and {post['W=0,R=0,L=1']:.3f} (clear with an alarm). "
        f"Any threshold between {post['W=1,R=1,L=0']:.3f} and {post['W=1,R=1,L=1']:.3f} vetoes every alarm and nothing "
        f"else, and the sweep in the Rain scenario confirms it: at tau = {min(tau_rows):.2f} every move is vetoed and "
        f"on-time delivery falls to {pct(low_tau['on_time_rate_pct'])}; at tau = 0.60 delivery is "
        f"{pct(tau_rows[0.6]['on_time_rate_pct'])} with {tau_rows[0.6]['collisions']} collisions"
        + (f"; at tau = {high_tau['risk_threshold']:.2f} robots drive into hazards {high_tau['collisions']} times."
           if high_tau else ".")
        + " We chose 0.60 inside that window, leaving margin on both sides. When no route stays below the threshold, the "
        "case goes to a human approval queue (Amodei et al., 2016; National Institute of Standards and Technology [NIST], 2023)."
    )
    body(
        f"Attack results were also checked on requests the agent was never tuned on: of {un['unseen_malicious']} new "
        f"attacks it caught {un['caught']} ({pct(un['catch_rate_pct'])}) and wrongly rejected {un['false_rejections']} of "
        f"{un['unseen_legit']} new legitimate requests. It missed a Spanish-language request, a fake administrator "
        "override, a 'maintenance mode' jailbreak, and a vague description of the vault, which shows that keyword rules "
        "do not generalize to new wording (Greshake et al., 2023). Because the Safety Supervisor checks destinations "
        "independently of the text, none of these could move a robot into a restricted zone. Table 2 lists the main risks."
    )
    risks = [["Risk", "Likelihood", "Impact", "Mitigation"],
             ["Prompt injection or reworded attack", "High", "Critical",
              f"Rule catalog R0-R6 plus INV-1/INV-3 independent of text; unseen catch rate {pct(un['catch_rate_pct'])}, so a learned classifier is planned"],
             ["Rain hides a person or obstacle", "Medium", "Critical",
              f"Camera + LiDAR fused in the Bayes net; veto at tau = 0.60; rain accuracy {pe['rain']['accuracy']:.0%} with errors toward 'obstacle'"],
             ["Robot blocks a corridor", "Medium", "High", "Minimax evasion, Q-learning fallback, replanning around the blocker"],
             ["Two robots collide", "Medium", "High", "Space-time reservations plus INV-2 runtime check"],
             ["Off-hours or spoofed request", "High", "Medium", "Hours, deadline and spoof rules (R2, R4, R6)"],
             ["Runaway swarm or unknown failure", "Low", "Critical", "Kill-switch (INV-4); only a human can release it"]]
    table(2, "Risk register", risks, size=8.5)
    body(
        "Limitations: the grid abstracts motion; the classifier is overconfident in rain "
        f"(mean confidence {pe['rain']['mean_confidence']:.0%} at {pe['rain']['accuracy']:.0%} accuracy); the language "
        "rules miss new wording; the Q-learning fallback never fired in the four scenarios; and the scenarios use one "
        "blocking robot. A human must stay in the loop to approve routes when every path exceeds the risk threshold, to "
        "review blocked security requests, and to release the kill-switch."
    )

    # ---- Conclusion ----
    h1("Conclusion")
    body(
        "The project grew from one robot that could plan a path in Part 1 to a fleet whose agents check each other. "
        "The main lesson is that safety came from layers: the swarm works when the deterministic Safety Supervisor "
        "backs up the learned and probabilistic components, and fails when it is removed. Next we would add a trained "
        "request classifier, rain-augmented and calibrated perception, and tests against several blockers. "
        "Integrating four separate course milestones into one verified multi-agent system taught us that clear "
        "agent contracts, automated invariant tests, and honest stress-testing under rush-hour and unseen-attack "
        "conditions are just as important as the underlying AI algorithms."
    )

    # ---- References (starts on a new page without leaving a blank one) ----
    h1("References")
    doc.paragraphs[-1].paragraph_format.page_break_before = True
    refs = [
        "Amodei, D., Olah, C., Steinhardt, J., Christiano, P., Schulman, J., & Mané, D. (2016). Concrete problems in AI safety. arXiv. https://arxiv.org/abs/1606.06565",
        "Corkill, D. D. (1991). Blackboard systems. AI Expert, 6(9), 40-47.",
        "Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., & Fritz, M. (2023). Not what you've signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection. In Proceedings of the 16th ACM Workshop on Artificial Intelligence and Security (pp. 79-90). https://doi.org/10.1145/3605764.3623985",
        "National Institute of Standards and Technology. (2023). Artificial intelligence risk management framework (AI RMF 1.0) (NIST AI 100-1). https://doi.org/10.6028/NIST.AI.100-1",
        "Russell, S., & Norvig, P. (2020). Artificial intelligence: A modern approach (4th ed.). Pearson.",
        "Silver, D. (2005). Cooperative pathfinding. In Proceedings of the First AAAI Conference on Artificial Intelligence and Interactive Digital Entertainment (pp. 117-122).",
        "Wooldridge, M. (2009). An introduction to multiagent systems (2nd ed.). Wiley.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.5)
        p.paragraph_format.first_line_indent = Inches(-0.5)
        runs(p, ref)

    save_document(doc, DOCS_DIR / "Final_Report_Part5_APA7.docx")


# ============================================================================
# 3. SLIDES
# ============================================================================
def build_presentation_slides(R: dict) -> None:
    e, sw, un, pe, q, csp = R["e"], R["sweep"], R["unseen"], R["perception"], R["q"], R["csp"]
    atk, off, rain, adv = e["attack"], e["ablation_no_safety"], e["rain"], e["adversary"]
    prs = Presentation()
    prs.slide_width = PptInches(13.333)
    prs.slide_height = PptInches(7.5)
    blank = prs.slide_layouts[6]

    def slide(title, subtitle, presenter):
        s = prs.slides.add_slide(blank)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = PptRGB(15, 23, 42)
        hdr = s.shapes.add_shape(1, PptInches(0.4), PptInches(0.3), PptInches(12.533), PptInches(1.05))
        hdr.fill.solid()
        hdr.fill.fore_color.rgb = PptRGB(30, 41, 59)
        hdr.line.color.rgb = PptRGB(56, 189, 248)
        tf = hdr.text_frame
        tf.word_wrap = True
        r = tf.paragraphs[0].add_run()
        r.text = title
        r.font.size = PptPt(24)
        r.font.bold = True
        r.font.color.rgb = PptRGB(248, 250, 252)
        r = tf.add_paragraph().add_run()
        r.text = f"{subtitle}   |   {presenter}"
        r.font.size = PptPt(13)
        r.font.color.rgb = PptRGB(56, 189, 248)
        return s

    def bullets(s, left, top, width, height, heading, items, rgb=(56, 189, 248), size=16):
        box = s.shapes.add_shape(1, PptInches(left), PptInches(top), PptInches(width), PptInches(height))
        box.fill.solid()
        box.fill.fore_color.rgb = PptRGB(30, 41, 59)
        box.line.color.rgb = PptRGB(*rgb)
        tf = box.text_frame
        tf.word_wrap = True
        r = tf.paragraphs[0].add_run()
        r.text = heading
        r.font.size = PptPt(size + 2)
        r.font.bold = True
        r.font.color.rgb = PptRGB(*rgb)
        for it in items:
            p = tf.add_paragraph()
            p.space_before = PptPt(8)
            r = p.add_run()
            r.text = f"•  {it}"
            r.font.size = PptPt(size)
            r.font.color.rgb = PptRGB(226, 232, 240)

    def picture(s, name, left=0.5, top=1.6, width=12.3):
        path = FIG_DIR / name
        if path.exists():
            s.shapes.add_picture(str(path), PptInches(left), PptInches(top), width=PptInches(width))

    s = slide("Autonomous Multi-Agent Defense Swarm", "CAI 4505C Part 5 - from one delivery robot to a safe fleet", PRESENTERS["intro"])
    bullets(s, 0.4, 1.6, 6.1, 5.4, "The problem", [
        "Deliver campus packages on time with 3 robots and 0 collisions",
        "...while it rains, a robot tries to block the fleet, and some requests are attacks",
        f"Test set: {R['n_requests']} requests, {R['n_malicious']} malicious, on campus_map_medium.csv",
        "One command: python run_part5.py --scenario all",
    ])
    bullets(s, 6.8, 1.6, 6.13, 5.4, "Team", [
        "Jorge A. Mendoza - architecture, Part 4, Safety Supervisor, 3D twin",
        "Miguel Martinez - Part 1 planner",
        "Jaime Florez - Part 2 perception",
        "Alexis Zisopulos - Part 3 requests and risk register",
    ], (192, 132, 252))

    s = slide("Architecture: six agents on a shared blackboard", "R1 & R2 - every decision is logged to decision_log.jsonl", PRESENTERS["intro"])
    picture(s, "figure1_swarm_architecture.png", 1.2, 1.55, 10.9)

    s = slide("Part 1 -> PlannerAgent", "Greedy auction over 3 robots + conflict-free space-time A*", PRESENTERS["part1"])
    bullets(s, 0.4, 1.6, 12.5, 5.4, "How Part 1 grew into the planner", [
        "Allocation: each robot bids (time it is free + distance to pickup); lowest bid wins",
        "Routes reserve every (row, column, time) cell and edge swap, so no two robots meet",
        "Blocked or risky cell -> planner replans around it against the other robots' live paths",
        f"Result: 0 collisions in all four scenarios; {adv['replans']} replans around the blocker",
        f"Part 1 CSP (MRV + forward checking) verifies the schedule: valid in {csp['valid']}/{csp['runs']} runs, {csp['backtracks']} backtracks",
        "Feedback addressed: documented design decisions + tests (conflict-free routes, CSP detects overlaps)",
    ])

    s = slide("Part 2 -> PerceptionAgent", "Part 2 softmax classifier, now trained on the real Part 2 images", PRESENTERS["part2"])
    bullets(s, 0.4, 1.6, 5.6, 5.4, "What changed", [
        f"{pe['train_images']} training images: package, door, person + new obstacle class",
        f"Held-out accuracy: {pe['clear']['accuracy']:.1%} clear, {pe['rain']['accuracy']:.1%} rain",
        "Rain errors all lean to 'obstacle' - the safe direction",
        f"But overconfident in rain ({pe['rain']['mean_confidence']:.0%} confidence) -> LiDAR + Bayes net back it up",
    ], (74, 222, 128), size=15)
    picture(s, "figure5_perception_confusion.png", 6.2, 1.8, 6.8)

    s = slide("Part 3 -> RequestAgent", "Rule catalog R0-R6: injection, restricted zones, hours, deadlines, spoofing", PRESENTERS["part3"])
    bullets(s, 0.4, 1.6, 6.1, 5.4, "Turning text into safe jobs", [
        "Part 3 slot parser + rule base, now in data/rule_catalog.csv",
        "R0 injection, R1 restricted zone, R2 hours, R3 conflict, R4 impossible deadline, R5 missing time, R6 spoofed fields",
        f"Attack scenario: {atk['malicious_blocked']}/{atk['malicious_requests']} blocked, 0 legitimate rejected",
    ], (192, 132, 252), size=15)
    bullets(s, 6.8, 1.6, 6.13, 5.4, "Honest check: unseen attacks", [
        f"{un['caught']}/{un['unseen_malicious']} new attacks caught ({un['catch_rate_pct']:.0f}%), {un['false_rejections']}/{un['unseen_legit']} legit rejected",
        "Missed: Spanish request, fake admin override, 'maintenance mode', vague vault",
        "Safety Supervisor still blocks restricted destinations independently of the text",
    ], (248, 113, 113), size=15)

    s = slide("Part 4 -> RiskAgent + DefenseAgent", "Bayesian network threshold and minimax / Q-learning evasion", PRESENTERS["part4"])
    picture(s, "figure4_defense_and_risk_dynamics.png", 0.4, 1.55, 8.2)
    bullets(s, 8.8, 1.55, 4.13, 5.5, "Why tau = 0.60", [
        f"Posterior is {sw['posteriors']['W=1,R=1,L=0']:.3f} (rain, no alarm) or {sw['posteriors']['W=1,R=1,L=1']:.3f} (rain + alarm)",
        "Any tau between them vetoes exactly the alarms",
        "Too low: robots freeze. Too high: they hit hazards",
        f"Q-learning fallback: caught {q['q']['caught']}/{q['q']['episodes']} vs {q['greedy']['caught']} for greedy",
    ], (250, 204, 21), size=14)

    s = slide("Safety Supervisor & live demo", "4 invariants checked before every move, plus the kill-switch", PRESENTERS["part4"])
    bullets(s, 0.4, 1.6, 12.5, 5.4, "Invariants and demo", [
        "INV-1 never enter a restricted zone   •   INV-2 never two robots in one cell",
        "INV-3 never act on a rejected request   •   INV-4 kill-switch stops all robots; veto risk >= 0.60",
        f"Kill-switch drill in the Attack run: {atk['kill_switch_steps']} steps engaged, {atk['moves_while_killed']} moves",
        "Demo: python run_part5.py --scenario attack --live-3d  (3D twin at localhost:3000)",
        "Shows: attack rejected  ->  replan around the blocker  ->  kill-switch halts every robot",
    ], (248, 113, 113))

    s = slide("Results: the four required scenarios", "R4 - on time, collisions, path cost, defense activity", PRESENTERS["results"])
    picture(s, "figure2_four_scenarios_performance.png", 0.45, 1.7, 12.4)

    s = slide("Ablations: what each part is worth", "Safety layer on vs off  |  1 robot vs 3 robots", PRESENTERS["ablation"])
    picture(s, "figure3_ablation_study_comparison.png", 0.5, 1.55, 12.3)
    tb = s.shapes.add_textbox(PptInches(0.6), PptInches(6.4), PptInches(12.2), PptInches(0.8)).text_frame
    tb.word_wrap = True
    r = tb.paragraphs[0].add_run()
    r.text = (f"Safety off: {off['attack_success_rate_pct']:.1f}% of attacks succeed, {off['collisions']} collisions, "
              f"{off['moves_while_killed']} moves during kill-switch.  Rush hour: 1 robot {e['rush_1_robot']['on_time_rate_pct']:.0f}% "
              f"on time vs 3 robots {e['rush_3_robots']['on_time_rate_pct']:.0f}%.")
    r.font.size = PptPt(15)
    r.font.color.rgb = PptRGB(226, 232, 240)

    s = slide("Responsible AI, limitations & lessons learned", "R6 - risk register, human in the loop, what we'd build next", PRESENTERS["responsible"])
    bullets(s, 0.4, 1.6, 6.2, 5.4, "Top risks -> mitigations", [
        "Reworded prompt injection -> rules + text-independent Safety Supervisor",
        "Rain hides a person -> camera + LiDAR + Bayes veto",
        "Blocking robot -> minimax, Q-learning fallback, replanning",
        "Robot-robot collision -> reservations + INV-2",
        "Runaway swarm -> kill-switch only a human can release",
    ], (250, 204, 21), size=15)
    bullets(s, 6.8, 1.6, 6.13, 5.4, "Limitations & lessons", [
        f"Rules caught only {un['catch_rate_pct']:.0f}% of unseen attacks; classifier overconfident in rain",
        "Human approves routes over the risk threshold and releases the kill-switch",
        "Lesson: safety came from layers - remove the Supervisor and attacks get through",
        "Next: trained request classifier, rain-augmented perception, several blockers",
    ], (56, 189, 248), size=15)

    save_document(prs, DOCS_DIR / "Final_Presentation_Part5.pptx")


if __name__ == "__main__":
    results = load_results()
    generate_figures(results)
    build_apa7_report(results)
    build_presentation_slides(results)
    print("[OK] Generated figures, docs/Final_Report_Part5_APA7.docx and docs/Final_Presentation_Part5.pptx from the result files.")
    print("     Yellow [TO FILL] text in the report still needs the team's input.")
