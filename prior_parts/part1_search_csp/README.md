# Part 1: Agent Architecture, Search & Constraint Satisfaction
**Course:** CAI4505C – Artificial Intelligence  
**Institution:** Miami Dade College  

## Project Overview
This project establishes a rational delivery agent architecture combining heuristic state-space search ($A^*$ and Greedy Best-First Search) and Constraint Satisfaction Problem (CSP) scheduling (Backtracking, Minimum Remaining Values heuristic, and Forward Checking). The system plans optimal, collision-free delivery paths across simulated campus grid maps and schedules multi-robot logistics without temporal conflicts.

---

## Directory Contents

| File | Description |
| :--- | :--- |
| `campus_map_small.csv` | $12 \times 12$ campus grid map with central obstacle barrier. |
| `campus_map_medium.csv` | $18 \times 18$ campus grid map with extended obstacle structure. |
| `sample_jobs.json` | Delivery requests dataset with start/goal coordinates, time windows, robot IDs, payloads, and priorities. |
| `search.py` | State-space heuristic search algorithms ($A^*$, Greedy Best-First Search) with Manhattan, Euclidean, and Octile heuristics. |
| `csp_scheduler.py` | Constraint satisfaction scheduler implementing MRV heuristic, standard Backtracking, and Forward Checking (`backtrack_fc`). |
| `run_part1.py` | Master integration pipeline executing spatial routing, CSP scheduling, and empirical benchmarks. |
| `test_part1.py` | Automated test suite verifying heuristic admissibility, search optimality, CSP inference, and pipeline integrity. |
| `generate_visuals.py` | High-resolution publication figure generator for grid paths, search comparisons, and schedule timelines. |
| `build_docx_report.py` | Automated script producing the formatted APA 7th Edition Word report (`Part1_Project_Report.docx`). |
| `Part1_Project_Report.md` | Full 2–3 page APA 7th Edition research report in Markdown format. |
| `Part1_Project_Report.docx` | Full 2–3 page APA 7th Edition research report in Microsoft Word format with embedded figures and tables. |
| `figure1_small_map_routes.png` | Plot of $A^*$ delivery paths on the Small Campus Map ($12 \times 12$). |
| `figure2_medium_map_routes.png` | Plot of $A^*$ delivery paths on the Medium Campus Map ($18 \times 18$). |
| `figure3_search_comparison.png` | Comparative chart of search exploration (nodes expanded) for $A^*$ vs. Greedy Best-First. |
| `figure4_csp_schedule.png` | Gantt timeline chart of conflict-free robot delivery schedules. |

---

## Execution Instructions

### 1. Run the Full Integrated Pipeline & Benchmarks
```bash
python run_part1.py
```
This executes:
- Spatial $A^*$ pathfinding across both small ($12 \times 12$) and medium ($18 \times 18$) campus maps.
- CSP time slot allocation using Backtracking with MRV and Forward Checking.
- Display of the final master delivery plan.
- Research benchmark experiments comparing $A^*$ and Greedy Best-First search across Manhattan, Euclidean, and Octile heuristics.

### 2. Run the Automated Test Suite
```bash
python -m unittest test_part1.py
```
Validates:
- Heuristic correctness (Manhattan, Euclidean, Octile).
- $A^*$ path optimality and obstacle avoidance.
- Greedy Best-First search feasibility.
- CSP MRV variable selection and consistency checking.
- Forward checking domain wipeout detection on overconstrained instances.
- Complete end-to-end integration and resource conflict avoidance.

### 3. Re-generate Visualization Plots
```bash
python generate_visuals.py
```

### 4. Build or Re-generate the APA Report (.docx)
```bash
python build_docx_report.py
```

---

## Deliverables Summary

1. **Identified Dataset:**
   - Maps: `campus_map_small.csv` ($12 \times 12$) and `campus_map_medium.csv` ($18 \times 18$).
   - Jobs: `sample_jobs.json` with delivery coordinates, resource IDs, deadlines, package weights, and priorities.
2. **Prepared Starter Code:**
   - Fully operational `search.py`, `csp_scheduler.py`, and `run_part1.py`.
3. **Short Report (2–3 Pages, APA 7th Edition):**
   - Available in both `Part1_Project_Report.docx` (Word) and `Part1_Project_Report.md` (Markdown).
   - Covers Agent Rationality (PEAS), state-space search concepts, dataset description, CSP + $A^*$ integration analysis, empirical evaluation tables, figures, and formal academic references.
