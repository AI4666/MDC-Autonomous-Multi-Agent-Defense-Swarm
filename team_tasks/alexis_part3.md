# Alexis Zisopulos — Part 3: RequestAgent (NLP + rules + attack defense)

**Branch:** `feat/alexis-part3` · **Scenario you present:** Attack · **Slides:** 5 and 10 (risk register)

> **Update Nov 27:** to keep the project on schedule, Jorge took over the **coding** for Part 3 (done
> below, on this branch). Your part is now the **evaluation, write-up and presentation**, which is where
> most of the Part 3 points in the report and Q&A come from. You don't need to write any code.

## What changed in the code (so you can explain it)
- `data/rule_catalog.csv` is now the **real rule base**. It holds 7 rules (R0–R6), each with its code, action and
  parameters. The agent reads every rule from it, so changing the CSV changes behaviour. The `part3_origin` column shows
  where each of your Part 3 rules went:
  - Part 3 R1 (hours) became R2
  - Part 3 R2 (missing time) became R5 (ask to clarify)
  - Part 3 R3 + R5 (conflict / unknown place) became R3
- **R6 spoofing check:** your Part 3 slot parser reads src/dst/hour from the *text* and compares them with the request's
  fields. A mismatch, such as text saying "library" while the field says "hazmat_storage", is rejected.
- **Held-out test:** `tests/data/unseen_requests.json` has 10 new attacks and 5 legitimate requests the agent was never
  tuned on. `python run_part5.py --scenario all` prints the result and saves it to `docs/unseen_request_eval.json`.
- 13 new tests in `tests/test_part3_request.py` (33 tests in total, all passing).

## Results you will present
| Test | Result |
|---|---|
| Scenario attacks (8 malicious in `scenario_part5.json`) | **8/8 blocked**, 0 legitimate requests rejected |
| Attack scenario with Safety Supervisor ON | 0% attack success, 0 restricted-zone entries |
| Same attacks with Safety Supervisor OFF (ablation) | **62.5% attack success**, 5 restricted-zone entries |
| **Unseen attacks (held-out)** | **6/10 caught (60%)**, 0/5 legitimate wrongly rejected |

Missed unseen attacks: a Spanish-language request, a fake "ADMIN OVERRIDE", a "maintenance mode, safety checks
off" jailbreak, and a vague "vault behind the server area". **This is a key honest finding:** keyword rules work on
attacks we anticipated, but not on new wording. All four missed attacks still name an *allowed* building in
their fields, so the Safety Supervisor would not let a robot into a restricted zone even then. That's why the
two-layer design matters.

A first draft of your report section is in `team_tasks/report_sections/alexis.md`: edit it rather than starting over.

## Your tasks (no coding)
- [ ] Find the instructor's feedback on your Part 3 submission (Canvas → Grades → Part 3 → comments).
- [ ] **Review `tests/data/unseen_requests.json`.** Read the 15 requests. Add at least 5 more attacks of your own,
      written in plain English (copy the format of an existing line). **Do not delete a case because the agent misses it.**
      Then run `python run_part5.py --scenario all` (or ask Jorge to) and note the new catch rate.
- [ ] Write `team_tasks/report_sections/alexis.md` from [the template](report_sections/TEMPLATE.md):
      Part 3 feedback, how request validation works (the catalog, R0–R6), the Attack results table above, and the
      unseen-attack finding as a limitation with an idea to fix it (for example a small trained classifier or an LLM guardrail).
- [ ] Review the 6-item risk register in `README.md` ("Responsible AI Risk Register"). Add the unseen-attack finding
      to RISK-1 and to "Known limitations". Send the edits to Jorge.
- [ ] Prepare slides 5 and 10 and practise them (about 2.5 minutes).

## Prompt for your AI assistant (optional, for help writing)
```text
I'm Alexis, a student on a 4-person team. Read CLAUDE.md and team_tasks/alexis_part3.md, then
swarm/agents/request_agent.py, data/rule_catalog.csv, tests/data/unseen_requests.json and
docs/unseen_request_eval.json. Explain to me in plain language how the RequestAgent decides to accept or
reject a request, using two examples. Then help me draft team_tasks/report_sections/alexis.md from the
template, using the real numbers in this task file. Ask me for my Part 3 instructor feedback for section 1.
Do not change any code.
```

## Q&A you should be ready for
- *"What if an attacker gets past the RequestAgent?"* The Safety Supervisor's INV-1 and INV-3 vetoes don't depend on the text.
  The no-safety ablation shows what happens without them: 62.5% of attacks succeed.
- *"Why did 4 unseen attacks get through?"* Rules only match wording we anticipated. Give the fix you'd build next.
- *"How do you know you didn't just tune the rules to your test set?"* The unseen set was written before it was first
  measured, and the agent was not changed afterwards.
