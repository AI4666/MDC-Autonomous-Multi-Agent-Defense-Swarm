# Report section — Jaime Florez (Part 2: PerceptionAgent)

> **DRAFT written by Jorge's AI assistant on Nov 27 from the code and results.** Jaime: please read it, fix
> anything that doesn't sound like you, and fill in section 1. If Jaime can't, Jorge or Miguel finishes it.
> Numbers come from `python run_part5.py --scenario all` and `python -m swarm.agents.perception_agent`.

## 1. Instructor feedback on Part 2 and what we changed
> Feedback: "[TO FILL: quote or paraphrase the comment from Canvas → Grades → Part 2]"
> Change: [TO FILL: what changed because of it]

Changes we made while integrating, whatever the feedback said:
- The Part 5 classifier used to train on made-up 64-number vectors. It now trains on the real Part 2 images.
- We added a fourth class, `obstacle` (cones and barriers), because the swarm has to tell obstacles from people,
  packages and doors.
- Accuracy is now measured on held-out images the classifier never trained on.

## 2. How Part 2 works inside the swarm
The PerceptionAgent uses the same softmax-regression classifier and preprocessing as Part 2: grayscale, 24×24
pixels, scaled to 0–1. It trains on 160 of the 200 images (50 per class) and keeps 40 aside for testing. During
a run, a robot's camera "sees" a held-out image of whatever is really in front of it, and the agent reports the
predicted class and its confidence. If it sees a person or obstacle on the route ahead, it posts that cell to the
blackboard as an obstacle. The Risk Agent then raises the risk there, and the Planner routes around it. Rain is
applied to the image itself: lower contrast, sensor noise and bright streaks.

One design choice came from a bug we found during integration. At first, if the camera misread a package at a
pickup as an "obstacle", the whole building was marked as blocked and on-time delivery fell to 64%. Now, checking
the item at the robot's own pickup or drop-off cell only logs `VERIFIED` or `MISREAD`. It never changes the map.

## 3. Results and what they mean (Rain scenario)
| | Held-out accuracy | Mean confidence |
|---|---|---|
| Clear | 95.0% | 97.6% |
| Rain | 76.5% | 90.5% |

In rain, every mistake is "something → obstacle". For example, half of the packages were called obstacles. That
is the safe direction: the robot slows or reroutes instead of driving into someone. But the model is
**overconfident** in rain: about 90% sure while wrong a quarter of the time. That's why the camera is never
trusted alone. LiDAR and the Part 4 Bayesian network give a second opinion, and the Safety Supervisor vetoes any
move with risk ≥ 0.60.

In the Rain scenario this layering worked: 8 of 34 camera checks were misreads, yet there were **0 collisions and
100% on-time delivery**. The cost was efficiency: 117 safety vetoes and 32 replans, and path cost rose from 372 to
400 steps (+7.5%). Weakness: the classifier was trained only on clear images.

## 4. Reflection: Part 2 → Part 5
In Part 2 the classifier was a standalone experiment judged by its accuracy. In Part 5 its mistakes have
consequences for other agents, and we learned that the *direction* of an error and how confident the model is
matter as much as accuracy. Next we would train with rain-augmented images (Part 2's `augment_image_array` already
does this) and calibrate the confidence.

## References used
- Russell, S., & Norvig, P. (2020). *Artificial intelligence: A modern approach* (4th ed.). Pearson.
