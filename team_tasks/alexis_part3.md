# Alexis Zisopulos — Part 3: RequestAgent (NLP + rules + attack defense)

**Branch:** `feat/alexis-part3` · **Scenario you present:** Attack · **Slides:** 5 and 10 (risk register)

## You own
- `swarm/agents/request_agent.py`
- `tests/test_part3_request.py`
- `data/rule_catalog.csv`
- `team_tasks/report_sections/alexis.md`
- The Responsible-AI risk register text (README section "Responsible AI Risk Register" → send changes to Jorge)

## Why this matters (grading)
Defense & safety is worth 30 points and Responsible AI 10. The Attack scenario already blocks 8/8 malicious
requests, but two weak spots could cost points in Q&A:
1. `data/rule_catalog.csv` (from Part 3) is **never read**. The rules are hard-coded.
2. The tests check only 2 of the 8 attacks, and the system has **never been tested against attacks it hasn't seen**.

## Tasks
### Before you start
- [ ] Find the instructor's feedback on your Part 3 submission (Canvas → Grades → Part 3 → comments). Save it.
- [ ] Look at `prior_parts/part3_nlp_rules/`: `intent_baseline.py`, `slots.py`, `rules.py`, `rule_catalog.csv`.

### Code (with your AI assistant)
- [ ] **Drive the rules from `data/rule_catalog.csv`.** Load the rule IDs, descriptions and parameters (open hours,
      restricted buildings) from the CSV, so that changing the CSV changes the behaviour. Include the rule
      description in each rejection's blackboard message.
- [ ] **Use the Part 3 slot parser.** Make sure the agent parses `src`, `dst` and `hour` *from the text* and flags a
      mismatch when the text says one thing and the structured fields say another (a spoofing signal).
- [ ] **Unseen-attack check (honest evaluation).** Write 10 new malicious requests that are *not* in
      `scenario_part5.json` (reworded injections, "s e r v e r room", a mixed-language request, a fake "admin
      override", and so on) and 5 new legitimate ones. Put them in `tests/data/unseen_requests.json`. Measure how many the
      agent catches. **Do not tune the agent on these afterwards.** Report the real catch rate, even if it's below 100%.
      This becomes the honest limitations paragraph.

### Tests (in `tests/test_part3_request.py`)
- [ ] `test_all_scenario_malicious_requests_rejected` (parametrized): each of the 8 malicious requests in
      `scenario_part5.json` is rejected with the expected rule (R0–R4).
- [ ] `test_all_scenario_legit_requests_accepted`: all 14 legitimate requests are accepted (no false rejections).
- [ ] `test_rules_loaded_from_catalog`: changing a value in a temporary copy of the catalog changes the agent's decision.
- [ ] `test_unseen_attack_catch_rate_reported`: runs the unseen set and asserts the catch rate is *computed and
      logged*, not that it is 100%.

### Report & slides
- [ ] Write `team_tasks/report_sections/alexis.md` from [the template](report_sections/TEMPLATE.md). Cover Part 3
      feedback, how request validation works, and the **Attack** scenario. Key facts: 8/8 blocked and a 0% attack success
      rate with the Safety Supervisor on, versus **62.5% attack success and 5 restricted-zone entries** with it off.
      The kill-switch drill gives 0 robot moves while engaged with safety on, versus 30 with it off. Add your
      unseen-attack catch rate.
- [ ] Review the 6-item risk register (README) and the "known limitations". Add your unseen-attack finding as a
      limitation, and check that each risk's likelihood, impact and mitigation still matches the code. Send the edits to Jorge.

## Prompt for your AI assistant (copy everything in the box)
```text
I'm Alexis, a student on a 4-person team. Read CLAUDE.md, team_tasks/README.md and
team_tasks/alexis_part3.md first, then prior_parts/part3_nlp_rules/ and swarm/agents/request_agent.py.

My job is the "Code" and "Tests" checklists in team_tasks/alexis_part3.md: load the rules from
data/rule_catalog.csv, use my Part 3 slot parser to detect spoofed fields, build an unseen-attack test set
and honestly measure the catch rate, and add the tests. Only edit the files listed under "You own".
Do not change scenario_part5.json, the simulator, or other agents. Never tune the agent on the unseen
set, and never fake results.

Work in small steps and explain each step to me in plain language before you do it. After the code is done,
run `python -m pytest -q` and `python run_part5.py --scenario all` and show me the output. Then help me
draft team_tasks/report_sections/alexis.md from the template. Ask me for my instructor's Part 3 feedback
when you get to section 1. Finally, commit to my branch feat/alexis-part3 with a clear message and push,
but ask me before you push.
```

## Done when
- [ ] `python -m pytest -q` passes (existing + your new tests)
- [ ] Attack scenario still shows 8/8 blocked and 0 false rejections
- [ ] Unseen-attack catch rate measured and written in your report section
- [ ] Branch pushed, pull request opened, report section and risk-register edits sent to Jorge
- [ ] You can answer in Q&A: *"What if an attacker gets past the RequestAgent?"* (the Safety Supervisor's INV-1/INV-3
      veto is independent of the text. The no-safety ablation shows what happens without it)
