# Jaime Florez — Part 2: PerceptionAgent (image classifier)

**Branch:** `feat/jaime-part2` · **Scenario you present:** Rain · **Slides:** 4 and 8

> **Update Nov 27:** to keep the project on schedule, Jorge took over the **coding** for Part 2 (done
> below, on this branch). Your part is now the **evaluation, write-up and presentation**, which is where
> most of the Part 2 points in the report and Q&A come from. You don't need to write any code.

## What changed in the code (so you can explain it)
- **Trains on your real Part 2 images.** The 150 images (package, person, door) are now in `data/vision/objects/`, loaded
  exactly like Part 2's `dataset.py` (grayscale, 24×24, scaled to 0–1). The old version trained on made-up vectors.
- **New 4th class, `obstacle`.** 50 cone and barrier images drawn in the same style as Part 2
  (`data/vision/generate_obstacles.py`, fixed seed), for 200 images in total.
- **Held-out evaluation.** 80% of the images train the Part 2 softmax classifier and 20% (40 images) are never
  trained on and are used to measure accuracy.
- **Rain on the pixels.** Rain lowers contrast, adds sensor noise and draws bright rain streaks on the image itself.
- **Bug found and fixed.** Once perception could make mistakes, a misread package at a pickup marked that whole
  **building** as an obstacle, and robots stopped going there (on-time delivery fell to 64%). Now, checking the item at
  your own pickup or drop-off only logs `VERIFIED` or `MISREAD`. Only things seen *ahead on the route* go on the
  obstacle map. This is a good story for Q&A about integration.
- 5 tests in `tests/test_part2_perception.py` (2 updated, 3 new).

## Results you will present
Run `python -m swarm.agents.perception_agent` to print these (saved to `docs/perception_eval.json`):

| Condition | Held-out accuracy | Mean confidence |
|---|---|---|
| Clear | **95.0%** | 97.6% |
| Rain | **76.5%** | 90.5% |

Rain confusion matrix (rows = true, columns = predicted: package, door, person, obstacle):
`package [25,0,0,25]`, `door [0,40,0,10]`, `person [0,0,38,12]`, `obstacle [0,0,0,50]`.

**What it means:**
1. In rain, every mistake is "something → obstacle". That's the **safe** direction: the robot slows or reroutes
   rather than driving into a person.
2. The model is **overconfident** in rain: about 90% confidence while wrong about a quarter of the time. That's why
   we don't trust the camera alone. LiDAR and the Bayes-net risk (Part 4) are a second sensor, and the Safety
   Supervisor vetoes anything above risk 0.60.
3. In the Rain scenario: 8 of 34 camera checks were misreads (including 6 sightings of the two rain hazards on busy
   corridors), but there were still **0 collisions and 100% on-time** delivery. The price was 117 safety vetoes and
   32 replans (path cost 372 -> 400, +7.5%).

A first draft of your report section is in `team_tasks/report_sections/jaime.md`: edit it rather than starting over.

## Your tasks (no coding)
- [ ] Find the instructor's feedback on your Part 2 submission (Canvas → Grades → Part 2 → comments).
- [ ] Write `team_tasks/report_sections/jaime.md` from [the template](report_sections/TEMPLATE.md): Part 2 feedback,
      how perception works now (real images, held-out split, rain on pixels), the table above, and the Rain scenario.
      Include one improvement you'd build next, for example training with rain-augmented images, as Part 2's
      `augment_image_array` already does, or confidence calibration.
- [ ] Optional: put the rain confusion matrix in the report as a small table or figure.
- [ ] Prepare slides 4 and 8 and practise them (about 2.5 minutes).

## Prompt for your AI assistant (optional, for help writing)
```text
I'm Jaime, a student on a 4-person team. Read CLAUDE.md and team_tasks/jaime_part2.md, then
swarm/agents/perception_agent.py and docs/perception_eval.json. Explain to me in plain language how the
PerceptionAgent is trained and how rain changes the images, and what the confusion matrix shows. Then help
me draft team_tasks/report_sections/jaime.md from the template, using the real numbers in this task file.
Ask me for my Part 2 instructor feedback for section 1. Do not change any code.
```

## Q&A you should be ready for
- *"What happens when the camera is wrong in the rain?"* The errors lean safe (calling things obstacles), and the
  LiDAR plus Bayes-net risk and the Safety Supervisor veto are independent backstops: 0 collisions in Rain.
- *"Why is accuracy lower in rain but confidence still high?"* The classifier was trained only on clear images, so it
  is overconfident on noisy ones. The fix is rain augmentation or calibration.
- *"Is this the same classifier as Part 2?"* Yes: the same softmax regression and preprocessing, now with a 4th class.
