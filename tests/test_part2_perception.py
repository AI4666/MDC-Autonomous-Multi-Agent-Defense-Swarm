"""
Automated Tests for Part 2 Perception Agent (Object Classification & Rain Sensor Degradation)
Owner: Jaime Florez (Part 2 Owner)
"""
from pathlib import Path

from swarm.blackboard import Blackboard
from swarm.agents.perception_agent import PerceptionAgent

TEST_LOG = str(Path("docs") / "_pytest_log.jsonl")


def test_perception_classifies_four_classes():
    """Held-out camera images of package, door, person and obstacle are classified correctly in clear weather.
    (Threshold is > 0.5 rather than the old 0.85: real Part 2 images are harder than the old synthetic vectors.)"""
    perc = PerceptionAgent(Blackboard(log_path=TEST_LOG))
    for label in ("package", "door", "person", "obstacle"):
        res = perc.step({"robot_id": "AMR-01", "cell": (3, 3), "stimulus": label})
        assert res["predicted_class"] == label
        assert res["confidence"] > 0.5


def test_perception_confidence_degrades_in_rain_and_flags_obstacles():
    """Rain lowers mean confidence on the held-out set, and an obstacle seen in rain is still flagged as blocking."""
    perc = PerceptionAgent(Blackboard(log_path=TEST_LOG))
    assert perc.evaluate("rain")["mean_confidence"] < perc.evaluate("clear")["mean_confidence"]
    assert perc.classify_observation("obstacle", weather="rain")["is_blocking"] is True


def test_perception_trains_on_part2_images():
    """The classifier is trained on the real Part 2 image files (plus the Part 5 obstacle class), not synthetic vectors."""
    perc = PerceptionAgent(Blackboard(log_path=TEST_LOG))
    assert perc.num_training_images >= 150
    assert len(perc.model.names) == 200
    assert {n.split("_")[0] for n in perc.model.names} == {"package", "door", "person", "obstacle"}


def test_held_out_accuracy_clear_vs_rain():
    perc = PerceptionAgent(Blackboard(log_path=TEST_LOG))
    clear, rain = perc.evaluate("clear"), perc.evaluate("rain")
    assert clear["accuracy"] >= 0.9
    assert clear["accuracy"] > rain["accuracy"]


def test_verifying_a_package_never_marks_the_building_as_an_obstacle():
    """A misread at the robot's own pickup / drop-off cell is logged, never added to the obstacle map."""
    bb = Blackboard(log_path=TEST_LOG)
    bb.weather = "rain"
    perc = PerceptionAgent(bb)
    for _ in range(10):
        perc.step({"robot_id": "AMR-01", "cell": (2, 3), "stimulus": "package", "register_obstacle": False})
    assert (2, 3) not in bb.dynamic_obstacles
    assert {m["decision"] for m in bb.messages} <= {"VERIFIED", "MISREAD"}
