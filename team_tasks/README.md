# Team Task Guide — Part 5 Final Project

**Due:** Sun Dec 6, 2026, 11:59 PM ET · **Team lead:** Jorge A. Mendoza

The code already runs end to end (`python run_part5.py --scenario all`, 20 tests passing). Each of you
now finishes **your own Part** inside the swarm, writes your section of the report, and gets ready to
present your slides. You do not have to be an expert programmer: an AI coding assistant will do most of
the typing. Your job is to follow the steps, read what it tells you, and check the result.

## Your task file
| Member | Task file | Branch |
| :--- | :--- | :--- |
| Miguel Martinez | [miguel_part1.md](miguel_part1.md) | `feat/miguel-part1` |
| Jaime Florez | [jaime_part2.md](jaime_part2.md) | `feat/jaime-part2` |
| Alexis Zisopulos | [alexis_part3.md](alexis_part3.md) | `feat/alexis-part3` |
| Jorge A. Mendoza | [jorge_lead_part4.md](jorge_lead_part4.md) | `main` (merges everyone) |

## Schedule
| Date | What |
| :--- | :--- |
| **Fri Nov 27 – Sat Nov 28** | Setup (below). Find your instructor feedback for your Part 1–4 submission. |
| **Sun Nov 29 – Tue Dec 1** | Do your code task + test with your AI assistant. Write your report section. |
| **Wed Dec 2 (end of day)** | Push your branch and open a pull request. Send Jorge your report section. |
| **Thu Dec 3** | Jorge merges, re-runs everything, updates the report and slides with the final numbers. |
| **Fri Dec 4** | Record the demo video together. Rehearse your slides (10 min total, about 2.5 min each). |
| **Sat Dec 5** | Buffer for problems. Final read-through. |
| **Sun Dec 6** | Jorge submits: repo link, report, slides, video link. |

## One-time setup (about 30 minutes)
1. Install **Python 3.11+** (python.org, and tick "Add Python to PATH") and **Git** (git-scm.com).
   Optional: **GitHub Desktop** if you prefer buttons to commands.
2. Install an AI coding assistant. We recommend **Claude Code** (claude.com/claude-code), either the
   desktop app or the terminal. It automatically reads this repo's `CLAUDE.md`. If you use a different
   assistant, tell it to read `CLAUDE.md` and your task file first.
3. Get the code and switch to your branch:
   ```bash
   git clone https://github.com/AI4666/MDC-Autonomous-Multi-Agent-Defense-Swarm.git
   cd MDC-Autonomous-Multi-Agent-Defense-Swarm
   git checkout feat/<your-name>-partN
   git merge origin/main
   pip install -r requirements.txt
   python -m pytest -q
   ```
   You should see `20 passed`. If you do not, ask your assistant to help, or message Jorge.
4. Open the folder in your AI assistant and paste the **"Prompt for your AI assistant"** from your task file.

## Rules that keep us from breaking each other's work
- Only change the files listed under **"You own"** in your task file.
- Never make the numbers look better than they are. Honest results with a good explanation get more
  points than perfect results we can't explain in Q&A.
- Run `python -m pytest -q` before every push. All tests must pass.
- Put your report text in `team_tasks/report_sections/<your-name>.md`, **not** in the Word file.
- Stuck for more than 30 minutes? Message the group chat with what you tried and the error message.

## What "done" means for everyone
- [ ] Your code task is finished and your new tests pass (`python -m pytest -q`)
- [ ] `python run_part5.py --scenario all` still runs
- [ ] Branch pushed and pull request opened to `main`
- [ ] `team_tasks/report_sections/<your-name>.md` written (feedback, your part, your scenario, what you learned)
- [ ] You can explain your agent and your scenario's numbers in 2–3 minutes without notes
