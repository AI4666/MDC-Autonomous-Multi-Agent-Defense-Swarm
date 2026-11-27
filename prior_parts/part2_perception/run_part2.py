import os
import json
import numpy as np
import pandas as pd
import openpyxl
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import TensorDataset, DataLoader

from dataset import load_dataset
from simple_linear import LinearClassifier

# PyTorch Simple CNN Architecture for Perception
class SimpleCNN(nn.Module):
    def __init__(self, num_classes=3):
        super().__init__()
        # Input shape: (B, 1, 24, 24)
        self.conv1 = nn.Conv2d(1, 8, kernel_size=3, padding=1)  # -> (8, 24, 24)
        self.pool1 = nn.MaxPool2d(2, 2)                         # -> (8, 12, 12)
        self.conv2 = nn.Conv2d(8, 16, kernel_size=3, padding=1) # -> (16, 12, 12)
        self.pool2 = nn.MaxPool2d(2, 2)                         # -> (16, 6, 6)
        self.fc1 = nn.Linear(16 * 6 * 6, 32)
        self.fc2 = nn.Linear(32, num_classes)
        self.relu = nn.ReLU()

    def forward(self, x):
        x = self.pool1(self.relu(self.conv1(x)))
        x = self.pool2(self.relu(self.conv2(x)))
        x = x.view(x.size(0), -1)
        x = self.relu(self.fc1(x))
        x = self.fc2(x)
        return x

def compute_detailed_metrics(cm, class_names):
    """
    Computes precision, recall, and F1-score from a confusion matrix.
    cm layout: rows = predictions, columns = ground truth (pred\\true format)
    """
    metrics = {}
    total_samples = np.sum(cm)
    total_correct = np.trace(cm)
    accuracy = float(total_correct / total_samples) if total_samples > 0 else 0.0

    precisions = []
    recalls = []
    f1s = []

    for idx, name in enumerate(class_names):
        tp = cm[idx, idx]
        pred_positives = np.sum(cm[idx, :]) # row sum
        actual_positives = np.sum(cm[:, idx]) # col sum

        prec = float(tp / pred_positives) if pred_positives > 0 else 0.0
        rec = float(tp / actual_positives) if actual_positives > 0 else 0.0
        f1 = float(2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

        precisions.append(prec)
        recalls.append(rec)
        f1s.append(f1)

        metrics[name] = {
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "support": int(actual_positives)
        }

    metrics["macro_avg"] = {
        "precision": round(float(np.mean(precisions)), 4),
        "recall": round(float(np.mean(recalls)), 4),
        "f1_score": round(float(np.mean(f1s)), 4)
    }
    metrics["accuracy"] = round(accuracy, 4)
    return metrics

def run_pipeline():
    print("=" * 60)
    print("CAI4505C Part 2: Robotic Perception & Computer Vision Pipeline")
    print("=" * 60)

    # 1. Load Dataset
    print("\n[Step 1] Loading synthetic object dataset...")
    X, y, label_map, filenames = load_dataset(return_filenames=True)
    num_samples, num_features = X.shape
    class_names = ["package", "person", "door"]
    print(f"Loaded {num_samples} samples with feature dimension {num_features} (24x24 pixels).")
    print(f"Class mapping: {label_map}")

    # 2. Train/Test Split (Load from vision_split.csv if present, else stratified 80/20)
    split_csv_path = "vision_split.csv"
    train_idx, test_idx = [], []
    if os.path.exists(split_csv_path):
        print(f"Reading split assignments from {split_csv_path}...")
        df_split = pd.read_csv(split_csv_path)
        lookup = {row["filepath"]: row["split"] for _, row in df_split.iterrows()}
        for i, f in enumerate(filenames):
            rel_f = f.replace("\\", "/")
            # match suffix
            suffix = "/".join(rel_f.split("/")[-4:])
            found = False
            for p, s in lookup.items():
                if p.endswith(os.path.basename(f)):
                    if s == "train":
                        train_idx.append(i)
                    else:
                        test_idx.append(i)
                    found = True
                    break
            if not found:
                train_idx.append(i)
    else:
        np.random.seed(42)
        idx = np.arange(num_samples)
        np.random.shuffle(idx)
        split = int(0.8 * num_samples)
        train_idx, test_idx = idx[:split], idx[split:]

    train_idx = np.array(train_idx)
    test_idx = np.array(test_idx)

    X_train, y_train = X[train_idx], y[train_idx]
    X_test, y_test = X[test_idx], y[test_idx]
    print(f"Dataset split: {len(X_train)} training samples, {len(X_test)} testing samples.")

    # 3. Baseline Linear / Softmax Classifier
    print("\n[Step 2] Training Baseline Linear (Softmax) Classifier...")
    model_baseline = LinearClassifier(lr=0.08, epochs=300, batch=16, random_state=42)
    model_baseline.fit(X_train, y_train)

    y_pred_baseline = model_baseline.predict(X_test)
    acc_baseline = float((y_pred_baseline == y_test).mean())
    print(f">> Baseline Test Accuracy: {acc_baseline * 100:.2f}%")

    # Construct Confusion Matrix (pred \ true format)
    k = len(class_names)
    cm_baseline = np.zeros((k, k), dtype=int)
    for t, p in zip(y_test, y_pred_baseline):
        cm_baseline[p, t] += 1

    print("\nBaseline Confusion Matrix (Rows = Predicted, Cols = True):")
    print(f"{'Pred \\ True':<12} {'Package':<10} {'Person':<10} {'Door':<10}")
    for i, name in enumerate(class_names):
        print(f"{name:<12} {cm_baseline[i, 0]:<10} {cm_baseline[i, 1]:<10} {cm_baseline[i, 2]:<10}")

    metrics_baseline = compute_detailed_metrics(cm_baseline, class_names)

    # 4. Data Augmentation Experiment
    print("\n[Step 3] Evaluating Augmented Dataset...")
    aug_path = "data/vision/augmented/*.png"
    X_aug, y_aug, _ = load_dataset(path=aug_path)
    if len(y_aug) > 0:
        print(f"Loaded {len(y_aug)} augmented samples from {aug_path}.")
        # Combine training with augmented data
        X_train_aug = np.vstack([X_train, X_aug])
        y_train_aug = np.concatenate([y_train, y_aug])

        model_aug = LinearClassifier(lr=0.08, epochs=300, batch=16, random_state=42)
        model_aug.fit(X_train_aug, y_train_aug)
        y_pred_aug = model_aug.predict(X_test)
        acc_aug = float((y_pred_aug == y_test).mean())
        print(f">> Augmented Linear Classifier Test Accuracy: {acc_aug * 100:.2f}%")

        cm_aug = np.zeros((k, k), dtype=int)
        for t, p in zip(y_test, y_pred_aug):
            cm_aug[p, t] += 1
        metrics_aug = compute_detailed_metrics(cm_aug, class_names)
    else:
        metrics_aug = None
        acc_aug = None
        cm_aug = None

    # 5. Convolutional Neural Network (CNN) Classifier
    print("\n[Step 4] Training Convolutional Neural Network (PyTorch CNN)...")
    torch.manual_seed(42)
    # Reshape features to (N, 1, 24, 24)
    X_tr_tensor = torch.tensor(X_train.reshape(-1, 1, 24, 24), dtype=torch.float32)
    y_tr_tensor = torch.tensor(y_train, dtype=torch.long)
    X_te_tensor = torch.tensor(X_test.reshape(-1, 1, 24, 24), dtype=torch.float32)
    y_te_tensor = torch.tensor(y_test, dtype=torch.long)

    train_loader = DataLoader(TensorDataset(X_tr_tensor, y_tr_tensor), batch_size=16, shuffle=True)
    cnn_model = SimpleCNN(num_classes=3)
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(cnn_model.parameters(), lr=0.003)

    cnn_loss_history = []
    cnn_model.train()
    for epoch in range(60):
        epoch_loss = 0.0
        for batch_x, batch_y in train_loader:
            optimizer.zero_grad()
            out = cnn_model(batch_x)
            loss = criterion(out, batch_y)
            loss.backward()
            optimizer.step()
            epoch_loss += loss.item()
        cnn_loss_history.append(epoch_loss / len(train_loader))

    cnn_model.eval()
    with torch.no_grad():
        test_out = cnn_model(X_te_tensor)
        y_pred_cnn = test_out.argmax(dim=1).numpy()
    acc_cnn = float((y_pred_cnn == y_test).mean())
    print(f">> CNN Classifier Test Accuracy: {acc_cnn * 100:.2f}%")

    cm_cnn = np.zeros((k, k), dtype=int)
    for t, p in zip(y_test, y_pred_cnn):
        cm_cnn[p, t] += 1
    metrics_cnn = compute_detailed_metrics(cm_cnn, class_names)

    # 6. Save JSON Deliverables
    print("\n[Step 5] Exporting Deliverables and Metric JSONs...")
    os.makedirs("src/part2_perception_cv", exist_ok=True)
    
    # Save standard vision_metrics.json (matches run_part2-1.py signature)
    standard_json = {
        "accuracy": float(acc_baseline),
        "confusion": cm_baseline.tolist(),
        "detailed_metrics": metrics_baseline,
        "models_evaluated": {
            "linear_baseline": {
                "accuracy": float(acc_baseline),
                "confusion": cm_baseline.tolist()
            },
            "linear_augmented": {
                "accuracy": float(acc_aug) if acc_aug is not None else None,
                "confusion": cm_aug.tolist() if cm_aug is not None else None
            },
            "cnn_deep_learning": {
                "accuracy": float(acc_cnn),
                "confusion": cm_cnn.tolist()
            }
        }
    }

    with open("src/part2_perception_cv/vision_metrics.json", "w") as f:
        json.dump(standard_json, f, indent=2)
    print("Exported src/part2_perception_cv/vision_metrics.json")

    with open("vision_metrics.json", "w") as f:
        json.dump(standard_json, f, indent=2)
    print("Exported vision_metrics.json (root mirror)")

    # 7. Update Confusion Matrix Template & Result CSVs
    df_cm = pd.DataFrame(
        cm_baseline,
        index=["package", "person", "door"],
        columns=["package", "person", "door"]
    )
    df_cm.index.name = "pred\\true"
    df_cm.to_csv("confusion_matrix_template.csv")
    df_cm.to_csv("confusion_matrix_results.csv")
    print("Populated confusion_matrix_template.csv and confusion_matrix_results.csv")

    # 8. Update Part2_Vision_Metadata.xlsx
    wb = openpyxl.load_workbook("Part2_Vision_Metadata.xlsx")
    if "MetricsTemplate" in wb.sheetnames:
        ws_cm = wb["MetricsTemplate"]
        ws_cm.delete_rows(1, ws_cm.max_row)
    else:
        ws_cm = wb.create_sheet("MetricsTemplate")

    ws_cm.append(["pred\\true", "package", "person", "door"])
    for r_idx, c_name in enumerate(["package", "person", "door"]):
        ws_cm.append([c_name, int(cm_baseline[r_idx, 0]), int(cm_baseline[r_idx, 1]), int(cm_baseline[r_idx, 2])])
    wb.save("Part2_Vision_Metadata.xlsx")
    print("Updated Part2_Vision_Metadata.xlsx sheet 'MetricsTemplate' with test results.")

    # 9. Print Final Summary Table
    print("\n" + "=" * 60)
    print("PERCEPTION PIPELINE BENCHMARK SUMMARY")
    print("=" * 60)
    print(f"{'Model Architecture':<25} {'Accuracy':<12} {'Macro Precision':<16} {'Macro Recall':<14} {'Macro F1':<10}")
    print("-" * 75)
    print(f"{'Baseline Softmax':<25} {acc_baseline*100:>6.2f}%      {metrics_baseline['macro_avg']['precision']:>12.4f}    {metrics_baseline['macro_avg']['recall']:>10.4f}    {metrics_baseline['macro_avg']['f1_score']:>8.4f}")
    if acc_aug is not None:
        print(f"{'Augmented Softmax':<25} {acc_aug*100:>6.2f}%      {metrics_aug['macro_avg']['precision']:>12.4f}    {metrics_aug['macro_avg']['recall']:>10.4f}    {metrics_aug['macro_avg']['f1_score']:>8.4f}")
    print(f"{'PyTorch CNN':<25} {acc_cnn*100:>6.2f}%      {metrics_cnn['macro_avg']['precision']:>12.4f}    {metrics_cnn['macro_avg']['recall']:>10.4f}    {metrics_cnn['macro_avg']['f1_score']:>8.4f}")
    print("=" * 60)

    return standard_json

if __name__ == "__main__":
    run_pipeline()
