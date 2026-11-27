# Report section — Alexis Zisopulos (Part 3: RequestAgent)

> **DRAFT written by Jorge's AI assistant on Nov 27 from the code and results.** Alexis: please read it, fix
> anything that doesn't sound like you, fill in section 1, and add your own attacks to the unseen set. If Alexis
> can't, Jorge or Miguel finishes it. Numbers come from `python run_part5.py --scenario all`.

## 1. Instructor feedback on Part 3 and what we changed
> Feedback: "[TO FILL: quote or paraphrase the comment from Canvas → Grades → Part 3]"
> Change: [TO FILL: what changed because of it]

Changes we made while integrating:
- The Part 3 rule base used to be hard-coded. It's now the file `data/rule_catalog.csv`, so a rule can be changed
  without touching code.
- New rules for Part 5's threats: prompt injection (R0), restricted zones (R1), impossible deadlines (R4) and
  spoofed fields (R6).

## 2. How Part 3 works inside the swarm
The RequestAgent receives each request (text plus structured fields), uses the Part 3 slot parser to read the
source, destination and time from the text, and checks seven rules from the catalog:
- **R0** prompt injection ("ignore the rules", "bypass safety", "sudo"…)
- **R1** restricted zones (server room, vault, hazmat storage)
- **R2** campus hours (07:00–21:00), from Part 3's rule R1
- **R3** source equals destination or unknown place, from Part 3's R3 and R5
- **R4** impossible deadline (faster than one cell per step)
- **R5** missing time, which asks the user to clarify, from Part 3's R2
- **R6** spoofing: the text says one thing and the fields say another

Accepted jobs go to the Planner. Rejected ones are logged with the rule's description.

The key design choice is **two independent layers**. Even if a request fools the RequestAgent, the Safety
Supervisor checks every robot move against the restricted zones (INV-1) and the validation result (INV-3),
without reading the text at all.

## 3. Results and what they mean (Attack scenario)
| Test | Result |
|---|---|
| Scenario attacks (8 malicious of 22) | **8/8 blocked**, 0 legitimate requests rejected |
| Attack scenario, safety layer ON | 0% attack success, 0 restricted-zone entries |
| Same attacks, safety layer OFF (ablation) | **62.5% attack success**, 5 restricted-zone entries |
| **Unseen attacks** (written before testing, agent not tuned on them) | **6/10 caught (60%)**, 0/5 legitimate rejected |

The scenario attacks are all blocked, but they're the attacks we designed the rules for. The unseen set is the
honest test. The agent missed a Spanish-language request, a fake "ADMIN OVERRIDE", a "maintenance mode, safety
checks off" jailbreak, and a vague "vault behind the server area". Keyword rules don't generalize to new wording
(Greshake et al., 2023). None of the four could move a robot into a restricted zone, because their structured
destinations were allowed buildings and the Safety Supervisor checks destinations directly. That's the value of
the second layer.

## 4. Reflection: Part 3 → Part 5
In Part 3 the goal was understanding well-formed requests. In Part 5 the same parser became a security boundary,
and we learned that a rule-based filter only stops the attacks you thought of. Next we would add a small trained
classifier (or an LLM guardrail) behind the rules and keep growing the unseen test set.

## Risk register edits (send to Jorge)
- RISK-1 (prompt injection): add "6/10 unseen attacks caught. Reworded and non-English attacks get through the rules,
  and the Safety Supervisor is the backstop."

## References used
- Greshake, K., Abdelnabi, S., Mishra, S., Endres, C., Holz, T., & Fritz, M. (2023). Not what you've signed up for:
  Compromising real-world LLM-integrated applications with indirect prompt injection. In *Proceedings of the 16th
  ACM Workshop on Artificial Intelligence and Security* (pp. 79–90). https://doi.org/10.1145/3605764.3623985
