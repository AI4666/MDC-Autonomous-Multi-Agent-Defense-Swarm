# Prior Parts 1–4 (reference copies)

Read-only reference copies of the Part 1–4 code and reports this swarm was built from, so every team
member (and their AI coding assistant) can see the original algorithms without needing the old folders.

| Folder | Part | Becomes in Part 5 |
| :--- | :--- | :--- |
| `part1_search_csp/` | A* search (`search.py`), CSP scheduling (`csp_scheduler.py`) | `swarm/agents/planner_agent.py` |
| `part2_perception/` | Linear classifier (`simple_linear.py`), vision dataset (`vision_labels.csv`) | `swarm/agents/perception_agent.py` |
| `part3_nlp_rules/` | Intents (`intent_baseline.py`), slots (`slots.py`), rules (`rules.py`, `rule_catalog.csv`) | `swarm/agents/request_agent.py` |
| `part4_bayes_rl_minimax/` | Bayes net (`bayes_net.py`), Q-learning (`mdp_rl.py`), minimax (`adversarial.py`) | `swarm/agents/risk_agent.py`, `swarm/agents/defense_agent.py` |

Do not edit these files. Port what you need into the `swarm/` agents. These copies come from Jorge's
versions of Parts 1–4. If your own Part N differs, or you received different instructor feedback, use
your own version and note it in your report section.
Image data and the docx/pdf reports are not copied.
