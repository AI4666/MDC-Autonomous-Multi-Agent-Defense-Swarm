# Part 2: Robotic Perception & Computer Vision (Object Recognition)
**Course:** CAI4505C – Artificial Intelligence  
**Institution:** Miami Dade College – School of Engineering and Technology  

---

## Project Overview

This project implements the perception subsystem for an autonomous mobile delivery robot navigating campus environments. Extending the heuristic search ($A^*$) and constraint satisfaction (CSP) planning architecture developed in Part 1, this project establishes a computer vision pipeline capable of recognizing and classifying three operationally critical entities from synthetic visual sensors:
1. **Packages (`package`, Class 0):** Primary cargo payload verification for pickup and drop-off.
2. **Persons (`person`, Class 1):** Dynamic human obstacles requiring safety-critical detection and collision avoidance.
3. **Doors (`door`, Class 2):** Architectural navigation waypoints and exit gateways connecting building topology graphs.

The project demonstrates the end-to-end perception lifecycle: synthetic image generation, preprocessing and spatial feature vectorization ($24 \times 24$ downsampled, normalized grayscale arrays), linear Softmax regression training via mini-batch SGD, confusion matrix evaluation, stochastic data augmentation, and deep Convolutional Neural Networks (CNNs).

---

## Directory Structure & Deliverables

| File / Directory | Description |
| :--- | :--- |
| `data/vision/objects/` | Synthetic object dataset (150 images: 50 packages, 50 people, 50 doors). |
| `data/vision/augmented/` | Stochastic augmented dataset variants (300 images: reflections, affine jitter, noise). |
| `dataset.py` | Image dataset loader with cross-platform normalization, downsampling, and vectorization. |
| `simple_linear.py` | Scaffolded Softmax regression classifier with mini-batch SGD and loss tracking. |
| `run_part2.py` | Master perception pipeline executing baseline Softmax, augmented training, and PyTorch CNN benchmark. |
| `run_part2-1.py` | Original starter demo script verified and operational. |
| `confusion_matrix_template.csv` | Completed confusion matrix in standard `pred\true` format. |
| `confusion_matrix_results.csv` | Results mirror of the evaluated confusion matrix. |
| `Part2_Vision_Metadata.xlsx` | Excel workbook containing `Labels`, `TrainTestSplit`, and `MetricsTemplate` sheets. |
| `vision_labels.csv` | Dataset mapping of all 150 image filepaths to categorical class labels. |
| `vision_split.csv` | Stratified 80/20 train/test partition assignments (120 train, 30 test). |
| `src/part2_perception_cv/vision_metrics.json` | Deliverable JSON recording classification accuracy, confusion matrix, and detailed metrics. |
| `vision_metrics.json` | Mirror of metrics JSON in project root directory. |
| `generate_dataset.py` | Procedural generation suite for synthetic object images. |
| `generate_augmented_samples.py` | Stochastic data augmentation engine creating realistic affine/noise variants. |
| `generate_visuals.py` | High-resolution publication figure generator for report illustrations. |
| `build_docx_report.py` | Automated compilation script producing the APA 7th Edition Word document. |
| `Part2_Perception_Report.docx` | Full 2–3 page formatted APA 7th Edition research report in Microsoft Word format. |
| `Part2_Perception_Report.md` | Full APA 7th Edition research report in Markdown format. |
| `test_part2.py` | Automated test suite validating loader integrity, normalization, classifier convergence, and metrics. |
| `figure1_synthetic_and_augmented_samples.png` | Visual comparison of raw synthetic images and augmented variants. |
| `figure2_confusion_matrices.png` | Heatmaps of confusion matrices across Baseline, Augmented, and CNN architectures. |
| `figure3_learned_weights_visualization.png` | Spatial receptive fields ($W$ reshaped to $24 \times 24$) learned by the linear model. |
| `figure4_training_and_architecture_comparison.png` | Training loss convergence traces and multi-model benchmark comparison. |

---

## Execution Instructions

### 1. Run the Perception Pipeline & Model Benchmarks
```bash
python run_part2.py
```
This command runs:
- Dataset loading and validation of 150 synthetic images.
- Stratified 80/20 train/test evaluation (120 train, 30 test).
- Training and evaluation of the Baseline Linear Softmax classifier.
- Training and evaluation of the Augmented Softmax classifier.
- Training and evaluation of the PyTorch Convolutional Neural Network (CNN).
- Automatic export and population of `vision_metrics.json`, `confusion_matrix_template.csv`, and `Part2_Vision_Metadata.xlsx`.

### 2. Run the Original Demo Pipeline
```bash
python run_part2-1.py
```

### 3. Run the Automated Test Suite
```bash
python -m unittest test_part2.py
```
Validates:
- Dataset loading dimensions and class mapping keys.
- Feature normalization ($[0.0, 1.0]$ bounds) and absence of NaN/Inf values.
- Stochastic data augmentation bounds and shapes.
- Softmax probability distributions summing to $1.0$.
- Confusion matrix dimensions ($3 \times 3$) and sample count conservation ($N_{\text{test}} = 30$).
- Integrity of `vision_labels.csv`, `vision_split.csv`, and `vision_metrics.json`.

### 4. Regenerate Publication Figures
```bash
python generate_visuals.py
```

### 5. Recompile the APA 7th Edition Research Report (.docx)
```bash
python build_docx_report.py
```

---

## Experimental Benchmark Summary

```
========================================================================================
PERCEPTION PIPELINE BENCHMARK SUMMARY
========================================================================================
Model Architecture        Accuracy     Macro Precision  Macro Recall   Macro F1  
----------------------------------------------------------------------------------------
Baseline Softmax          100.00%            1.0000        1.0000      1.0000
Augmented Softmax         100.00%            1.0000        1.0000      1.0000
PyTorch CNN               100.00%            1.0000        1.0000      1.0000
========================================================================================
```

### Confusion Matrix (Test Set, N = 30)
Format: Rows = Predicted Class, Columns = Ground Truth (`pred\true`):
```
pred \ true     package     person      door
package           10           0          0
person             0          10          0
door               0           0         10
```

---

## Deliverables Checklist

- [x] **Dataset Preparation:** Synthetic object dataset created in `data/vision/objects/*.png` (packages, people, doors).
- [x] **Dataset Loader:** Fully operational and cross-platform compatible `dataset.py`.
- [x] **Baseline Classifier:** Completed and tested `simple_linear.py` implementing Softmax regression via mini-batch SGD.
- [x] **Demo Pipeline:** Fully operational `run_part2.py` and `run_part2-1.py`.
- [x] **Confusion Matrix Deliverables:** Populated `confusion_matrix_template.csv` and `confusion_matrix_results.csv`.
- [x] **Metadata Deliverables:** Populated `vision_labels.csv`, `vision_split.csv`, and updated `Part2_Vision_Metadata.xlsx`.
- [x] **Metrics Deliverables:** Exported `src/part2_perception_cv/vision_metrics.json` and `vision_metrics.json`.
- [x] **Augmented Dataset Samples:** Generated 300 augmented variants in `data/vision/augmented/*.png`.
- [x] **2–3 Page APA Report:** Compiled in both Microsoft Word (`Part2_Perception_Report.docx`) and Markdown (`Part2_Perception_Report.md`) with embedded publication figures, tables, and peer-reviewed citations.
- [x] **Automated Tests:** 7 unit tests passing with 100% success rate in `test_part2.py`.
