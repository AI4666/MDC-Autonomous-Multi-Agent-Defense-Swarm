# Jaime Florez — Part 2: PerceptionAgent (image classifier)

**Branch:** `feat/jaime-part2` · **Scenario you present:** Rain · **Slides:** 4 and 8

## You own
- `swarm/agents/perception_agent.py`
- `tests/test_part2_perception.py`
- `data/vision/` (new folder for the images the agent trains on)
- `team_tasks/report_sections/jaime.md`

## Why this matters (grading)
The rubric gives 30 points for perception "running inside the swarm". Today the PerceptionAgent trains on
**made-up feature vectors**. It never looks at the Part 2 images, and `data/vision_labels.csv` is unused.
Your job is to make it learn from the real Part 2 dataset.

## Tasks
### Before you start
- [ ] Find the instructor's feedback on your Part 2 submission (Canvas → Grades → Part 2 → comments). Save it.
- [ ] Look at `prior_parts/part2_perception/`: `simple_linear.py` (softmax classifier), `dataset.py` (image loader),
      `generate_dataset.py`, and the 150 images in `data/vision/objects/` (package, person and door).

### Code (with your AI assistant)
- [ ] **Train on the real images.** Copy `prior_parts/part2_perception/data/vision/objects/` into `data/vision/objects/`.
      Make PerceptionAgent load them (24×24 grayscale, flattened, like Part 2's `dataset.py`) and train the softmax
      classifier on them. Add `Pillow` to `requirements.txt`.
- [ ] **Add the 4th class, `obstacle`.** Part 2 had only 3 classes, but Part 5 needs package, door, person *and* obstacle.
      Use the same drawing approach as `generate_dataset.py` to generate about 50 obstacle images (for example
      cones or boxes) into `data/vision/objects/obstacle_XX.png`, with a fixed random seed.
- [ ] **Rain = degraded images.** Keep the "rain lowers confidence" behaviour, but apply it to the image pixels
      (noise plus lower contrast) instead of the made-up vectors.
- [ ] Keep the agent's `step()` input and output exactly the same: `predicted_class`, `confidence`, `is_blocking`.
      The simulator calls it with `stimulus` set to `"package"`, `"door"`, `"person"` or `"obstacle"`, so pick a held-out
      image of that class to classify.
- [ ] Report a held-out accuracy and confusion matrix (clear vs rain) from a small helper function.

### Tests (in `tests/test_part2_perception.py`)
- [ ] Keep the 2 existing tests passing (the confidence ≥ 0.85 threshold may need adjusting. Explain why if you do).
- [ ] `test_perception_trains_on_part2_images`: the classifier was trained on at least 150 real images.
- [ ] `test_held_out_accuracy_clear_vs_rain`: held-out accuracy in clear weather is at least 0.9 and higher than in rain.

### Report & slides
- [ ] Write `team_tasks/report_sections/jaime.md` from [the template](report_sections/TEMPLATE.md). Cover Part 2
      feedback, how perception works, and the **Rain** scenario. Key facts: the 22% LiDAR false-alarm rate in rain
      causes about 100 safety vetoes and 26 replans, and costs about 5% extra path, yet there are 0 collisions and
      100% on-time delivery. Explain the "confirm before replanning" design (two alarms, or the camera, before rerouting).
- [ ] Send Jorge updated numbers for slides 4 and 8, including your clear vs rain accuracy.

## Prompt for your AI assistant (copy everything in the box)
```text
I'm Jaime, a student on a 4-person team. Read CLAUDE.md, team_tasks/README.md and
team_tasks/jaime_part2.md first, then everything in prior_parts/part2_perception/ (except the images)
and swarm/agents/perception_agent.py.

My job is the "Code" and "Tests" checklists in team_tasks/jaime_part2.md: make PerceptionAgent train on
my real Part 2 images, add an "obstacle" class, model rain as image degradation, and add the tests.
Only edit the files listed under "You own". Keep the agent's step() input and output the same so the
simulator still works. Do not change scenario_part5.json, the simulator, or other agents. Never fake results.

Work in small steps and explain each step to me in plain language before you do it. After the code is done,
run `python -m pytest -q` and `python run_part5.py --scenario all` and show me the output. Then help me
draft team_tasks/report_sections/jaime.md from the template. Ask me for my instructor's Part 2 feedback
when you get to section 1. Finally, commit to my branch feat/jaime-part2 with a clear message and push,
but ask me before you push.
```

## Done when
- [ ] `python -m pytest -q` passes (existing + your new tests)
- [ ] `python run_part5.py --scenario all` still runs (the rain numbers may change a little. That's fine, so note them)
- [ ] Branch pushed, pull request opened, report section sent to Jorge
- [ ] You can answer in Q&A: *"What happens when the camera is wrong in the rain?"* (LiDAR + Bayes-net risk is a
      second sensor, and the Safety Supervisor vetoes anything above the 0.60 risk threshold)
