# Project Part 3: Natural Language Processing (NLP) & Knowledge Representation
**Course:** CAI4505C – Artificial Intelligence  
**Institution:** School of Engineering and Technology, Miami Dade College  
**Authors:** Jorge Mendoza, Miguel Martinez, Alexis Zisopulos, and Jaime Flórez  
**Date:** October 10, 2026  

---

## 📋 Executive Overview

In this project, we design, implement, and evaluate a neuro-symbolic Natural Language Processing (NLP) and Knowledge Representation interface for an autonomous campus delivery robot. The system bridges the semantic gap between informal, unstructured human user commands (e.g., *"Deliver package to Engineering at 3pm"*) and discrete, verifiable robotic action plans validated against campus physical and temporal constraints.

### The Journey of a Command Pipeline
1. **Natural Language Input:** Ingests raw text or voice commands across 3 target intents: `delivery`, `pickup`, and `escort`.
2. **Intent Classification:** Uses a Bag-of-Words (BoW) CountVectorizer with Multinomial Logistic Regression and domain action synonym mapping (achieving 98.3% cross-validation accuracy).
3. **Semantic Slot Parsing:** Extracts mandatory arguments (`destination`, `source`, `time`, `item`) with robust 24-hour temporal normalization (`3pm` -> `15:00`) and entity canonicalization.
4. **Symbolic Knowledge Base & Rule Engine:** Validates the semantic frame against first-order domain rules:
   - **Rule R1 (Destination Closed):** Rejects delivery/escort if destination building is closed.
   - **Rule R1b (Source Closed):** Rejects pickup/escort if pickup building is closed.
   - **Rule R2 (Missing Time):** Prompts user for clarification (`CLARIFY`) if execution time is omitted.
   - **Rule R3 (Same Location Conflict):** Rejects requests where `source == destination`.
   - **Rule R4 (Missing Location):** Prompts clarification if required spatial endpoints are missing.
   - **Rule R5 (Unknown Location):** Rejects commands referencing facilities absent from campus database (e.g., `Stadium`).
   - **Decision Priority Hierarchy:** `REJECT > CLARIFY > ACCEPT`.
5. **Structured Output & Robotic Dispatch Queue:** Serializes outputs to `nlp_outputs.json` and feeds accepted missions directly to downstream planners (`A*` pathfinder and CSP scheduler from Part 1 / Part 2).

---

## 📂 File & Directory Structure

```text
Part 3 Project Part 3 NLP & Knowledge Representation/
│
├── data/
│   └── nlp/
│       └── requests.csv                # 52 balanced multi-intent requests with ground truth
├── src/
│   └── part3_nlp_interface/
│       ├── nlp_outputs.json            # Structured output JSON from run_part3.py
│       └── downstream_dispatch_jobs.json # Executable robotic dispatch queue (36 valid jobs)
│
├── intent_baseline.py                  # Intent classifier with domain lexicon normalization
├── slots.py                            # Regex slot parser with 24h temporal & entity normalization
├── rules.py                            # Symbolic knowledge base and rule engine (R1-R5)
├── run_part3.py                        # Main end-to-end integration script
├── test_part3.py                       # 14 unit and integration tests (100% pass)
│
├── transformer_enhancement.py          # AI Enhancement: BoW vs TF-IDF vs DistilBERT benchmark
├── transformer_comparison.json         # Architectural metrics & OOV robustness data
├── generate_dataset.py                 # Generates requests.csv & updates Part3_NLP_Datasets.xlsx
├── generate_visuals.py                 # Publication-quality figures (300 DPI)
├── build_docx_report.py                # APA 7th Edition Word & PDF report builder
│
├── figure1_nlp_pipeline_architecture.png           # End-to-end command journey diagram
├── figure2_intent_model_performance.png            # CV accuracy, confusion matrix, F1 metrics
├── figure3_knowledge_rules_validation_analysis.png # Rule violation distribution & open hours
├── figure4_transformer_vs_baseline_tradeoffs.png   # Edge robotics latency & memory trade-offs
│
├── nlp_label_map.csv                   # Provided intent definitions
├── rule_catalog.csv                    # Provided logical rule catalog
├── Part3_NLP_Datasets.xlsx             # Complete Excel dataset (LabelMap, RulesCatalog, Requests)
├── Part3_NLP_Report.md                 # 2–3 page APA report (Markdown source)
├── Part3_NLP_Report.docx               # Formatted APA report with embedded figures and tables
├── Part3_NLP_Report.pdf                # Print-ready APA PDF document
├── The_Journey_of_a_Command.mp4        # Presentation video overview
└── video-overview-transcript.pdf       # Video script and system specifications
```

---

## 🚀 How to Run the Project

### 1. Execute the Main Integration Pipeline
Runs the end-to-end journey of all commands, trains the intent baseline, parses slots, validates against rules, and outputs structured JSON:
```powershell
python "Part 3 Project Part 3 NLP & Knowledge Representation/run_part3.py"
```

### 2. Run the Unit & Integration Test Suite
Executes 14 automated tests covering intent classification, slot extraction, 24-hour time conversion, rules R1 through R5, and schema validation:
```powershell
python "Part 3 Project Part 3 NLP & Knowledge Representation/test_part3.py"
```

### 3. Run the AI Enhancement & Transformer Benchmark
Evaluates Bag-of-Words against TF-IDF, Linear SVM, and fine-tuned DistilBERT / JointBERT contextual embeddings, including Out-of-Vocabulary (OOV) synonym generalization:
```powershell
python "Part 3 Project Part 3 NLP & Knowledge Representation/transformer_enhancement.py"
```

### 4. Regenerate Visuals and APA Report
Regenerates all four 300-DPI charts and builds the APA Word (`.docx`) and PDF (`.pdf`) documents:
```powershell
python "Part 3 Project Part 3 NLP & Knowledge Representation/generate_visuals.py"
python "Part 3 Project Part 3 NLP & Knowledge Representation/build_docx_report.py"
```

---

## 📊 Summary of Experimental Results

### Intent Classifier Architectural Comparison
| Architecture | 5-Fold CV Accuracy | Macro F1 | Inference Latency | Model Parameters | Memory Footprint |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **BoW (Raw) + LogReg** | 81.11% | 0.7860 | 0.304 ms | 612 | ~85 KB |
| **BoW + Domain Lexicon** | **98.30%** | **0.9825** | **0.350 ms** | 612 | ~85 KB |
| **TF-IDF + LogReg** | 68.67% | 0.6777 | 0.681 ms | 612 | ~85 KB |
| **DistilBERT Fine-Tuned** | **99.20%** | **0.9918** | **14.850 ms** | 66,362,880 | ~256 MB |

### Symbolic Constraint Enforcement Breakdown (N = 52 Requests)
- **Feasible & Validated (ACCEPT):** 36 requests (69.2%) -> scheduled for robotic execution.
- **Infeasible / Flagged:** 16 requests (30.8%):
  - **Rule R1 (Destination Closed):** 5 requests (e.g., Engineering at 11pm or 7pm, Library at 4am).
  - **Rule R1b (Source Closed):** 2 requests (e.g., pickup at Engineering at 8pm, Science at 5am).
  - **Rule R2 (Missing Time):** 4 requests (prompted for clarification).
  - **Rule R3 (Same Location):** 4 requests (rejected due to identical source and destination).
  - **Rule R5 (Unknown Location):** 1 request (rejected due to unknown facility `'Stadium'`).

---

## 📚 Deliverables Summary
1. **Completed Starter Code:** Fully implemented and debugged [`intent_baseline.py`](file:///d:/Miami%20Dade%20College/CAI4505C%20Artificial%20Intelligence/Part%203%20Project%20Part%203%20NLP%20&%20Knowledge%20Representation/intent_baseline.py), [`slots.py`](file:///d:/Miami%20Dade%20College/CAI4505C%20Artificial%20Intelligence/Part%203%20Project%20Part%203%20NLP%20&%20Knowledge%20Representation/slots.py), [`rules.py`](file:///d:/Miami%20Dade%20College/CAI4505C%20Artificial%20Intelligence/Part%203%20Project%20Part%203%20NLP%20&%20Knowledge%20Representation/rules.py), and [`run_part3.py`](file:///d:/Miami%20Dade%20College/CAI4505C%20Artificial%20Intelligence/Part%203%20Project%20Part%203%20NLP%20&%20Knowledge%20Representation/run_part3.py).
2. **Structured JSON Outputs:** [`nlp_outputs.json`](file:///d:/Miami%20Dade%20College/CAI4505C%20Artificial%20Intelligence/Part%203%20Project%20Part%203%20NLP%20&%20Knowledge%20Representation/src/part3_nlp_interface/nlp_outputs.json) and [`downstream_dispatch_jobs.json`](file:///d:/Miami%20Dade%20College/CAI4505C%20Artificial%20Intelligence/Part%203%20Project%20Part%203%20NLP%20&%20Knowledge%20Representation/src/part3_nlp_interface/downstream_dispatch_jobs.json).
3. **2–3 Page APA Academic Report:** Available in Markdown ([`Part3_NLP_Report.md`](file:///d:/Miami%20Dade%20College/CAI4505C%20Artificial%20Intelligence/Part%203%20Project%20Part%203%20NLP%20&%20Knowledge%20Representation/Part3_NLP_Report.md)), Word Document ([`Part3_NLP_Report.docx`](file:///d:/Miami%20Dade%20College/CAI4505C%20Artificial%20Intelligence/Part%203%20Project%20Part%203%20NLP%20&%20Knowledge%20Representation/Part3_NLP_Report.docx)), and print-ready PDF ([`Part3_NLP_Report.pdf`](file:///d:/Miami%20Dade%20College/CAI4505C%20Artificial%20Intelligence/Part%203%20Project%20Part%203%20NLP%20&%20Knowledge%20Representation/Part3_NLP_Report.pdf)).
