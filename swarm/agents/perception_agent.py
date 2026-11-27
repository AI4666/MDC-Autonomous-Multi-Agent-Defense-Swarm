"""
Agent 2: Perception Agent (Part 2 Integration — Softmax Linear Classifier on the Part 2 image dataset)
Owner: Jaime Florez (Part 2 Owner)

Trains the Part 2 softmax-regression classifier (`simple_linear.py`) on the real Part 2 images
(package / person / door, from `generate_dataset.py`) plus a 4th Part 5 class, `obstacle`
(data/vision/generate_obstacles.py). Images are loaded like Part 2's `dataset.py`: grayscale,
resized to 24x24, scaled to [0, 1], flattened.

Rain is modelled on the pixels: lower contrast (wet lens / haze), Gaussian sensor noise and a few
bright rain streaks. Accuracy on a held-out split is reported for clear vs rain.
"""
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

from swarm.agents.base_agent import BaseAgent
from swarm.blackboard import Blackboard

IMAGE_DIR = Path(__file__).resolve().parents[2] / "data" / "vision" / "objects"
IMG_SIZE = 24
TEST_FRACTION = 0.2
SEED = 42


class SoftmaxLinearClassifier:
    """Softmax Regression (Multinomial Logistic Regression) with mini-batch SGD, from Part 2 simple_linear.py."""

    def __init__(self, lr: float = 0.15, epochs: int = 120, batch: int = 16, random_state: int = 42):
        self.lr = lr
        self.epochs = epochs
        self.batch = batch
        self.random_state = random_state
        self.W = None
        self.b = None

    def _softmax(self, z: np.ndarray) -> np.ndarray:
        z_shifted = z - z.max(axis=1, keepdims=True)
        e = np.exp(z_shifted)
        return e / (e.sum(axis=1, keepdims=True) + 1e-9)

    def fit(self, X: np.ndarray, y: np.ndarray) -> "SoftmaxLinearClassifier":
        rng = np.random.RandomState(self.random_state)
        n, d = X.shape
        k = int(y.max() + 1)
        self.W = rng.randn(d, k).astype(np.float32) * 0.01
        self.b = np.zeros(k, dtype=np.float32)

        for _ in range(self.epochs):
            perm = rng.permutation(n)
            Xs, ys = X[perm], y[perm]
            for i in range(0, n, self.batch):
                Xb = Xs[i : i + self.batch]
                yb = ys[i : i + self.batch]
                P = self._softmax(Xb @ self.W + self.b)
                Y = np.eye(k, dtype=np.float32)[yb]
                self.W -= self.lr * (Xb.T @ (P - Y)) / len(Xb)
                self.b -= self.lr * (P - Y).mean(axis=0)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self._softmax(X @ self.W + self.b)


def load_image(path: Path) -> np.ndarray:
    """Part 2 dataset.py preprocessing: grayscale, 24x24, [0, 1], flattened."""
    img = Image.open(path).convert("L").resize((IMG_SIZE, IMG_SIZE))
    return (np.asarray(img, dtype=np.float32) / 255.0).flatten()


def degrade_for_rain(x: np.ndarray, rng: np.random.RandomState) -> np.ndarray:
    """Rain on the camera: contrast drops toward grey, Gaussian noise, and 2-3 bright vertical streaks."""
    img = x.reshape(IMG_SIZE, IMG_SIZE).copy()
    img = 0.5 + 0.45 * (img - 0.5)
    img += rng.normal(0.0, 0.12, img.shape)
    for col in rng.choice(IMG_SIZE, size=rng.randint(2, 4), replace=False):
        top = rng.randint(0, IMG_SIZE // 2)
        img[top : top + rng.randint(6, 14), col] += 0.35
    return np.clip(img, 0.0, 1.0).flatten().astype(np.float32)


class _TrainedModel:
    """Loads the images, splits train / held-out, trains once and is shared by every PerceptionAgent."""

    _cache: Dict[str, "_TrainedModel"] = {}

    def __init__(self, image_dir: Path, classes: Tuple[str, ...]):
        files = sorted(image_dir.glob("*.png"))
        X, y, names = [], [], []
        for f in files:
            cls = f.name.split("_")[0]
            if cls in classes:
                X.append(load_image(f))
                y.append(classes.index(cls))
                names.append(f.name)
        if not X:
            raise FileNotFoundError(f"No training images found in {image_dir} (run data/vision/generate_obstacles.py)")
        self.X = np.array(X, dtype=np.float32)
        self.y = np.array(y, dtype=np.int64)
        self.names = names

        # Stratified train / held-out split with a fixed seed
        rng = np.random.RandomState(SEED)
        test_idx: List[int] = []
        for k in range(len(classes)):
            idx = np.where(self.y == k)[0]
            rng.shuffle(idx)
            test_idx.extend(idx[: max(1, int(round(len(idx) * TEST_FRACTION)))].tolist())
        self.test_idx = np.array(sorted(test_idx))
        self.train_idx = np.array([i for i in range(len(self.y)) if i not in set(test_idx)])

        self.clf = SoftmaxLinearClassifier(lr=0.2, epochs=120, random_state=SEED)
        self.clf.fit(self.X[self.train_idx], self.y[self.train_idx])

    @classmethod
    def get(cls, image_dir: Path, classes: Tuple[str, ...]) -> "_TrainedModel":
        key = f"{image_dir.resolve()}|{','.join(classes)}"
        if key not in cls._cache:
            cls._cache[key] = cls(image_dir, classes)
        return cls._cache[key]


class PerceptionAgent(BaseAgent):
    """
    Classifies what a robot's camera sees (package, door, person, obstacle) with the Part 2 classifier
    and reports its confidence. Person and obstacle are "blocking" and are added to the blackboard.
    Input:  {"robot_id": str, "cell": (r, c), "stimulus": "package" | "door" | "person" | "obstacle"}
    Output: {"predicted_class", "confidence", "probabilities", "is_blocking", "image", ...}
    """

    CLASSES = ("package", "door", "person", "obstacle")

    def __init__(self, blackboard: Blackboard, image_dir: Optional[Path] = None):
        super().__init__("PerceptionAgent", blackboard)
        self.model = _TrainedModel.get(Path(image_dir or IMAGE_DIR), self.CLASSES)
        self.clf = self.model.clf
        self._next_view: Dict[str, int] = {c: 0 for c in self.CLASSES}
        self._rain_rng = np.random.RandomState(SEED)

    @property
    def num_training_images(self) -> int:
        return int(len(self.model.train_idx))

    def _held_out_image(self, label: str) -> Tuple[np.ndarray, str]:
        """The camera 'sees' held-out images of the true class, cycling through them in order."""
        k = self.CLASSES.index(label)
        idx = [i for i in self.model.test_idx if self.model.y[i] == k]
        i = idx[self._next_view[label] % len(idx)]
        self._next_view[label] += 1
        return self.model.X[i], self.model.names[i]

    def classify_observation(self, raw_feature: str, weather: str = "clear") -> Dict[str, Any]:
        """Classify a held-out camera image of `raw_feature` under clear or rainy conditions."""
        label = raw_feature.lower().strip()
        if label not in self.CLASSES:
            label = "obstacle" if ("block" in label or "hazard" in label) else "package"

        x, name = self._held_out_image(label)
        if weather == "rain":
            x = degrade_for_rain(x, self._rain_rng)

        probs = self.clf.predict_proba(x.reshape(1, -1))[0]
        pred_idx = int(np.argmax(probs))
        predicted_class = self.CLASSES[pred_idx]
        return {
            "true_class": label,
            "predicted_class": predicted_class,
            "confidence": round(float(probs[pred_idx]), 3),
            "probabilities": {self.CLASSES[i]: round(float(probs[i]), 3) for i in range(len(self.CLASSES))},
            "weather": weather,
            "image": name,
            "is_blocking": predicted_class in ("person", "obstacle"),
        }

    def evaluate(self, weather: str = "clear", rain_trials: int = 5) -> Dict[str, Any]:
        """Held-out accuracy, mean confidence and confusion matrix (rows = true, cols = predicted)."""
        k = len(self.CLASSES)
        conf = np.zeros((k, k), dtype=int)
        confidences = []
        rng = np.random.RandomState(SEED + 1)
        trials = rain_trials if weather == "rain" else 1
        for _ in range(trials):
            for i in self.model.test_idx:
                x = self.model.X[i]
                if weather == "rain":
                    x = degrade_for_rain(x, rng)
                p = self.clf.predict_proba(x.reshape(1, -1))[0]
                conf[self.model.y[i], int(np.argmax(p))] += 1
                confidences.append(float(p.max()))
        return {
            "weather": weather,
            "held_out_images": int(len(self.model.test_idx)),
            "accuracy": round(float(np.trace(conf) / conf.sum()), 3),
            "mean_confidence": round(float(np.mean(confidences)), 3),
            "classes": list(self.CLASSES),
            "confusion_matrix": conf.tolist(),
        }

    def step(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Input:  {"robot_id", "cell", "stimulus", "register_obstacle": bool (default True)}
        register_obstacle=False is used when a robot verifies the item at its own pickup / drop-off
        cell: a misread there is logged, but the building is never marked as an obstacle.
        """
        robot_id = input_data.get("robot_id", "AMR-01")
        cell: Tuple[int, int] = tuple(input_data.get("cell", (0, 0)))
        stimulus = input_data.get("stimulus", "package")
        register = bool(input_data.get("register_obstacle", True))

        result = self.classify_observation(stimulus, weather=self.blackboard.weather)
        result["robot_id"] = robot_id
        result["cell"] = cell
        result["misread"] = result["predicted_class"] != result["true_class"]

        if register and result["is_blocking"] and cell not in self.blackboard.dynamic_obstacles:
            self.blackboard.dynamic_obstacles.append(cell)

        if not register:
            decision = "MISREAD" if result["misread"] else "VERIFIED"
        else:
            decision = "OBSTACLE_DETECTED" if result["is_blocking"] else "CLEAR"
        self.blackboard.post_message(self.name, "Blackboard", "PERCEPTION_REPORT", result, decision=decision)
        return result


if __name__ == "__main__":
    # python -m swarm.agents.perception_agent  -> held-out accuracy + confusion matrices for the report
    import json

    agent = PerceptionAgent(Blackboard(log_path=str(Path("docs") / "_perception_eval_log.jsonl")))
    report = {"training_images": agent.num_training_images,
              "clear": agent.evaluate("clear"), "rain": agent.evaluate("rain")}
    Path("docs/perception_eval.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for w in ("clear", "rain"):
        r = report[w]
        print(f"{w:>5}: accuracy {r['accuracy']:.1%} | mean confidence {r['mean_confidence']:.1%} | "
              f"{r['held_out_images']} held-out images")
        print("       rows = true, cols = predicted", r["classes"])
        for cls, row in zip(r["classes"], r["confusion_matrix"]):
            print(f"       {cls:>8}: {row}")
    print("Saved docs/perception_eval.json")
