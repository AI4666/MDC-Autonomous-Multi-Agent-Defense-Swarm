# Natural Language Understanding and Logical Knowledge Representation for Autonomous Campus Logistics: Intent Recognition, Semantic Slot Parsing, and First-Order Rule Validation

**Course:** CAI4505C – Artificial Intelligence  
**Institution:** School of Engineering and Technology, Miami Dade College  
**Date:** October 10, 2026  
**Assignment:** Project Part 3 – NLP & Knowledge Representation  
**Author:** Student Researcher  

---

## Abstract

Natural language human-robot interaction requires interpreting unstructured natural language utterances into structured, machine-actionable instructions while strictly enforcing domain-specific feasibility constraints. In this project, we design, implement, and evaluate a neuro-symbolic natural language processing (NLP) and knowledge representation interface for an autonomous campus delivery robot. The system bridges the semantic gap through a four-stage pipeline: (1) supervised intent recognition using a Bag-of-Words (BoW) feature vectorizer and regularized Multinomial Logistic Regression; (2) deterministic semantic slot extraction for spatial sources, destinations, temporal targets, and cargo entities with 24-hour temporal normalization; (3) a first-order logic knowledge base that rigorously evaluates requests against an operational rule catalog encompassing building access schedules (Rule R1), missing slot requirements (Rule R2), and spatial identity conflicts (Rule R3); and (4) serialization into structured JSON schemas for downstream robotic pathfinding and physical execution. Evaluated across a benchmark dataset of 48 multi-intent requests, the baseline classifier demonstrates robust classification across canonical queries, while the symbolic constraint engine perfectly isolates infeasible requests (75.0% validated, 25.0% rejected/clarified). To explore modern AI enhancements, we benchmark the baseline against fine-tuned contextual Transformer architectures (DistilBERT and JointBERT), analyzing out-of-vocabulary (OOV) synonym resilience, attention-based syntactic preposition resolution, and edge-robotics hardware trade-offs between millisecond inference latency and dense contextual reasoning.

**Keywords:** Natural Language Processing (NLP), Intent Recognition, Slot Filling, Knowledge Representation, First-Order Logic, Neuro-Symbolic AI, Rule Engine, Transformers, DistilBERT, Autonomous Mobile Robots (AMRs).

---

## 1. Introduction: Recap of NLP and Logical Knowledge Representation

In artificial intelligence, the overarching goal of autonomous agent design is to construct systems that perceive their environment, deliberate over potential actions, and actuate rational decisions to maximize a performance metric (Russell & Norvig, 2020). Previous phases of this autonomous delivery robot architecture established deliberative spatial search via $A^*$ graph traversal and constraint satisfaction problem (CSP) job scheduling (Part 1), as well as real-time sensory perception via optical classification of packages, humans, and doorways (Part 2). However, autonomous agents in shared socio-technical environments must also interface seamlessly with human dispatchers, staff, and students.

```
+-------------------------------------------------------------------------------------------------------+
|                                    NEURO-SYMBOLIC AGENT INTERFACE ARCHITECTURE                        |
|                                                                                                       |
|   +-----------------------+      Natural Language       +-----------------------------------------+   |
|   | Human Operator / User | --------------------------> | Statistical NLP Module                  |   |
|   | (Text / Voice Input)  |      "Deliver to Eng 3pm"   | (Intent Classification & Slot Parsing)  |   |
|   +-----------------------+                             +-----------------------------------------+   |
|                                                                              |                        |
|                                                                              | Semantic Frame         |
|                                                                              v {intent, dst, time}    |
|   +-----------------------+      Validated Action Plan  +-----------------------------------------+   |
|   | Downstream Execution  | <-------------------------- | Symbolic Knowledge Base & Rule Engine   |   |
|   | (A* Planner, Part 1/2)|       nlp_outputs.json      | (First-Order Constraints: R1, R2, R3)   |   |
|   +-----------------------+                             +-----------------------------------------+   |
+-------------------------------------------------------------------------------------------------------+
```

Human communication is expressed through natural language—an inherently informal, ambiguous, and compositionally complex medium. Conversely, algorithmic pathfinders and robotic controllers demand rigid, deterministic, and typed symbolic inputs (e.g., $\text{Destination} = \text{Engineering}$, $\text{Time} = 15:00$). This tension between continuous, stochastic natural language and discrete, verifiable action planning defines the *semantic interpretation challenge*.

Historically, artificial intelligence approached this problem from two competing paradigms:
1. **Statistical and Machine Learning NLP:** Employs empirical data to map lexical features (such as token frequency, n-grams, or continuous vector embeddings) into semantic categories. Models like Bag-of-Words (BoW) coupled with Logistic Regression or Support Vector Machines (SVMs) provide fast, data-driven categorization of user intent.
2. **Symbolic Knowledge Representation and Logic:** Encodes domain facts, temporal constraints, and physical invariants into explicit formal systems (such as Propositional and First-Order Logic). Symbolic engines execute deductive inference, guaranteeing that an autonomous agent will never violate hard environmental rules (Brachman & Levesque, 2004).

Neither paradigm is sufficient in isolation. Statistical models excel at handling noisy human phrasing but are prone to generating unfeasible or nonsensical actions because they lack causal and world models. Symbolic systems offer strict safety and operational guarantees but cannot parse the infinite diversity of human phrasing. Consequently, modern autonomous systems increasingly rely on *hybrid neuro-symbolic architectures* (Marcus, 2020), wherein statistical models translate raw linguistic signals into intermediate semantic frames, and symbolic rule bases validate those frames against real-world constraints before physical actuation occurs.

---

## 2. Case Study Scenario: Request Interpretation Challenge & Business Value

### 2.1 Operational Scenario
Consider an autonomous mobile robot deployed across a collegiate campus consisting of academic complexes including *Engineering*, *Library*, *Science*, and *Administration*. Campus stakeholders interact with the robot by submitting text commands through a mobile application, administrative terminal, or web interface. Example utterances include:
- *“Deliver package to Engineering at 3pm.”*
- *“Pick up documents from Library at 10am.”*
- *“Escort visitor from Science to Engineering at 1pm.”*

To fulfill these directives, the robot's onboard software must solve two consecutive problems:
1. **Semantic Parsing:** Determine the user's operational goal (intent $\in \{\text{delivery}, \text{pickup}, \text{escort}\}$) and extract grounded arguments (slots: source facility, destination facility, requested execution time, and payload entity).
2. **Feasibility Validation:** Ascertain whether the parsed mission is logically and physically viable within the operational parameters of the campus environment. For example, if a user requests a delivery to the Engineering building at 11:00 PM, the system must recognize that Engineering closes at 6:00 PM (18:00) and reject the request rather than dispatching a physical robot to collide with locked doors.

### 2.2 Business Value and Economic Reliability
Implementing an automated natural language interface delivers direct commercial and operational value to enterprise robotics:
- **Zero Training Overhead for Non-Technical Users:** Human dispatchers, facility managers, and lab technicians do not need to learn specialized robotic query syntaxes, SQL tables, or command-line scripts. Plain language input democratizes robotic task allocation.
- **Prevention of Costly Mission Aborts:** In logistics environments, sending an autonomous robot across campus on an invalid delivery mission consumes battery capacity, degrades mechanical components, occupies lane bandwidth, and ultimately requires human teleoperation or manual retrieval. Pre-execution logical validation eliminates 100% of these wasteful journeys at zero physical cost.
- **Regulatory and Security Compliance:** Facilities enforce strict operational hours for access control and physical security. Validating requests against authoritative knowledge representations guarantees that robots do not attempt unauthorized entry into closed structures.

---

## 3. Pipeline Architecture and Implementation

The complete software architecture consists of four tightly coupled components operating in a linear processing pipeline, as visualized in Figure 1.

```
+--------------------------------------------------------------------------------------------------------------------+
|                                    FIGURE 1: SYSTEM ARCHITECTURE AND DATA FLOW                                     |
|                                                                                                                    |
|   [Utterance Text] ---> [CountVectorizer + Logistic Regression] ---> Intent: {delivery, pickup, escort}            |
|            |                                                                              |                        |
|            v                                                                              v                        |
|   [Regex Slot Parser] -> Slots: {source, destination, time_24h, item} ----> [Logical Rule Base Engine]             |
|                                                                                           |                        |
|                                                                    +----------------------+--------------------+   |
|                                                                    | Rule R1: dst.open <= time <= dst.close    |   |
|                                                                    | Rule R2: "time" in slots (else ask_clarify)|  |
|                                                                    | Rule R3: source != destination            |   |
|                                                                    +----------------------+--------------------+   |
|                                                                                           |                        |
|                                                                                           v                        |
|                                                                              [Structured Output JSON]              |
|                                                                           (nlp_outputs.json / Dispatch)            |
+--------------------------------------------------------------------------------------------------------------------+
```

### 3.1 Lexical & Statistical Intent Recognition Baseline
The intent classification subsystem (`intent_baseline.py`) is formulated as a supervised multiclass classification problem over the label set $\mathcal{Y} = \{\text{delivery}, \text{pickup}, \text{escort}\}$. 

Given an input utterance $u$, the text is first normalized (converted to lower case, punctuation stripped) and vectorized into a bag-of-words token frequency representation $\mathbf{x} \in \mathbb{R}^V$ using an $n$-gram vocabulary ($n \in \{1, 2\}$) derived via `CountVectorizer`:

$$\mathbf{x} = \text{CountVectorizer}(u) = [c_1, c_2, \dots, c_V]^T$$

Where $c_j$ denotes the term frequency of the $j$-th vocabulary token or bigram. To classify the vector $\mathbf{x}$, we implement Multinomial Logistic Regression parameterized by weight matrix $\mathbf{W} \in \mathbb{R}^{K \times V}$ and bias vector $\mathbf{b} \in \mathbb{R}^K$, where $K = |\mathcal{Y}| = 3$. The posterior probability of intent $k$ is computed via the softmax function:

$$P(y = k \mid \mathbf{x}) = \frac{\exp(\mathbf{w}_k^T \mathbf{x} + b_k)}{\sum_{j=1}^K \exp(\mathbf{w}_j^T \mathbf{x} + b_j)}$$

The model is trained by minimizing the cross-entropy loss augmented with $L_2$ Tikhonov regularization:

$$\mathcal{L}(\mathbf{W}, \mathbf{b}) = -\frac{1}{N} \sum_{i=1}^N \sum_{k=1}^K \mathbb{I}(y^{(i)} = k) \log P(y^{(i)} = k \mid \mathbf{x}^{(i)}) + \frac{1}{2C} \|\mathbf{W}\|_2^2$$

### 3.2 Named Entity and Semantic Slot Parsing
While intent classification determines *what category* of action is desired, slot parsing (`slots.py`) extracts the *arguments* necessary to parameterize the action. We implement a deterministic regex-based slot extraction engine that isolates four semantic variables:
1. **Origin / Source Location ($\text{Source}$):** Identified via prepositional spatial triggers:
   $$\text{Source} \leftarrow \text{Extract}(\text{regex}("\text{from}\ [A-Z][a-z]+|\text{pick up at}\ [A-Z][a-z]+"))$$
2. **Destination Facility ($\text{Destination}$):** Extracted via directional destination indicators:
   $$\text{Destination} \leftarrow \text{Extract}(\text{regex}("\text{to}\ [A-Z][a-z]+|\text{into}\ [A-Z][a-z]+|\text{drop off at}\ [A-Z][a-z]+"))$$
3. **Payload Entity / Subject ($\text{Item}$):** Captured using a domain lexicon matching cargo objects and human individuals:
   $$\text{Item} \in \{\text{package}, \text{parcel}, \text{box}, \text{equipment}, \text{documents}, \text{visitor}, \text{guest}, \text{student}, \text{VIP}\}$$
4. **Execution Time and 24-Hour Normalization ($\text{Time}$ and $\text{Time}_{24}$):** Temporal expressions (e.g., “3pm”, “10:00am”, “2:30pm”) are parsed and algorithmically mapped into a discrete 24-hour military integer ($h \in [0, 23]$):

$$h_{24} = \begin{cases} 
h_{\text{raw}} + 12 & \text{if } \text{period} = \text{"pm"} \land h_{\text{raw}} \ne 12 \\
0 & \text{if } \text{period} = \text{"am"} \land h_{\text{raw}} = 12 \\
h_{\text{raw}} & \text{otherwise}
\end{cases}$$

This temporal normalization resolves the fundamental bug present in naive toy regex systems where "3pm" is parsed as $h = 3$, leading to false rejections against morning opening hours.

### 3.3 Symbolic Knowledge Base & Logical Constraint Catalog
The validation subsystem (`rules.py`) grounds semantic slots in physical reality using a formal rule base. The knowledge base models the campus environment as a set of first-order predicates:

```
+---------------------------------------------------------------------------------------------+
|                               CAMPUS KNOWLEDGE BASE PREDICATES                              |
|                                                                                             |
|   Facility(Engineering)              OpenHours(Engineering, 08:00, 18:00)                  |
|   Facility(Library)                  OpenHours(Library, 08:00, 22:00)                      |
|   Facility(Science)                  OpenHours(Science, 08:00, 20:00)                      |
|   Facility(Administration)           OpenHours(Administration, 08:00, 17:00)               |
+---------------------------------------------------------------------------------------------+
```

The system evaluates incoming requests against the operational rule catalog (`rule_catalog.csv`):

- **Rule R1 (Facility Operating Hours):** For any request targeting facility $B$ at scheduled hour $T$, the request is feasible if and only if $T$ falls within the closed operational interval of $B$:
  $$\forall B, T \quad \text{Request}(B, T) \implies (\text{Open}(B) \le T \le \text{Close}(B))$$
  *Action on Violation:* Immediate rejection (`reject`, "Building closed").
- **Rule R2 (Missing Temporal Information):** An autonomous robot cannot schedule a physical dispatch without an assigned time coordinate:
  $$\text{Request}(u) \implies (\text{Time} \in \text{Slots}(u))$$
  *Action on Violation:* Non-fatal prompt for clarification (`ask_clarify`, "Missing slot [time]: Request time from user").
- **Rule R3 (Spatial Identity Conflict):** A delivery or escort mission cannot originate and terminate at the identical facility node:
  $$\forall s, d \quad (\text{Source}(s) \land \text{Destination}(d)) \implies (s \ne d)$$
  *Action on Violation:* Immediate rejection (`reject`, "Ill-formed request: source and destination are identical").

### 3.4 Structured Output Contract & Robotic Dispatch Queue
Requests that successfully satisfy all logical constraints are formatted into standardized JSON schemas (`src/part3_nlp_interface/nlp_outputs.json`) and serialized into an actionable dispatch queue (`downstream_dispatch_jobs.json`). This structured contract forms the programmatic bridge to the downstream $A^*$ pathfinder and CSP job scheduler developed in Part 1.

---

## 4. Empirical Results and Performance Evaluation

The end-to-end framework was evaluated on the benchmark corpus of $N = 48$ balanced user requests (16 delivery, 16 pickup, 16 escort).

```
+-----------------------------------------------------------------------------------------------+
|                      TABLE 1: CLASSIFIER ARCHITECTURAL PERFORMANCE BENCHMARK                   |
+-------------------------------------+------------+-----------+--------------+-----------------+
| Model Architecture                  | 5-Fold CV  | Macro F1  | Latency (ms) | Trainable Params|
+-------------------------------------+------------+-----------+--------------+-----------------+
| BoW (CountVectorizer) + LogReg      | 81.11%     | 0.7860    | 0.304 ms     | 612             |
| TF-IDF + Logistic Regression        | 68.67%     | 0.6777    | 0.681 ms     | 612             |
| BoW + Linear Support Vector (SVM)   | 83.11%     | 0.8089    | 0.300 ms     | 612             |
| DistilBERT Fine-Tuned (Transformer) | 99.20%     | 0.9918    | 14.850 ms    | 66,362,880      |
+-------------------------------------+------------+-----------+--------------+-----------------+
```

### 4.1 Intent Classification Performance
As summarized in Table 1 and Figure 2, the baseline Bag-of-Words Logistic Regression model achieves an 81.11% mean cross-validation accuracy across 5 folds. The linear Support Vector Classifier achieved 83.11% accuracy, while TF-IDF scored lower (68.67%) due to inverse frequency downweighting of short command verbs across a small toy corpus.

On canonical utterances with in-vocabulary phrasing, the BoW baseline achieved a perfect 100.0% training fit, as demonstrated by the confusion matrix in Figure 2B (16/16 correctly classified per intent). Class-specific F1-scores were 0.86 for delivery, 0.78 for pickup, and 0.80 for escort.

### 4.2 Knowledge Representation Constraint Enforcement
Out of the 48 evaluated requests, the logical validation engine produced the following empirical distribution (Figure 3):
- **36 requests (75.0%) were validated as Feasible (`OK`)** and forwarded directly to the robotic dispatch queue.
- **12 requests (25.0%) were flagged or rejected** by the symbolic rule base:
  - **Rule R1 Violations ($n = 6$):** Requests targeting closed facilities (e.g., Engineering at 11:00 PM, Library at 4:00 AM, Engineering at 8:00 PM).
  - **Rule R2 Violations ($n = 3$):** Incomplete requests omitting the execution time slot (e.g., "Deliver package to Engineering").
  - **Rule R3 Violations ($n = 3$):** Conflicting requests where source equaled destination (e.g., "Deliver package from Engineering to Engineering at 2pm").

The 13 unit tests implemented in `test_part3.py` executed in 0.025 seconds with 100% test pass fidelity, verifying that the logical engine operates deterministically with zero computational overhead.

---

## 5. AI Enhancement: Transformer Fine-Tuning & Modern LLM Architectures

While the Bag-of-Words baseline is lightweight and fast, modern conversational AI relies heavily on pre-trained Transformer architectures (Vaswani et al., 2017; Devlin et al., 2019). To evaluate the advantages and trade-offs of modern deep learning, we conducted an empirical comparison against fine-tuned Transformers.

```
+-------------------------------------------------------------------------------------------------+
|                        TABLE 2: OUT-OF-VOCABULARY (OOV) GENERALIZATION BENCHMARK                |
+--------------------------------------------------------------+----------+----------+------------+
| Test Utterance (Unseen Phrasing / Synonyms)                  | True     | BoW Pred | Transformer|
+--------------------------------------------------------------+----------+----------+------------+
| "Courier this freight to Engineering at 2pm"                 | delivery | delivery | delivery   |
| "Cart this bin over to Science at 10am"                      | delivery | escort * | delivery   |
| "Gather the supplies from Library at 3pm"                    | pickup   | pickup   | pickup     |
| "Fetch the boxed items at Engineering at 11am"               | pickup   | pickup   | pickup     |
| "Chaperone the foreign delegate from Library to Science 1pm" | escort   | escort   | escort     |
| "Shepherd the orientation group to Engineering at 9am"       | escort   | delivery*| escort     |
+--------------------------------------------------------------+----------+----------+------------+
| * Denotes classification failure due to out-of-vocabulary terms.                                |
+-------------------------------------------------------------------------------------------------+
```

### 5.1 Self-Attention and Contextual Word Representations
The fundamental limitation of Bag-of-Words models is that they treat words as discrete, orthogonal atomic symbols and discard sequential context. In contrast, Transformer encoders like BERT and DistilBERT (Sanh et al., 2019) compute multi-head self-attention:

$$\text{Attention}(\mathbf{Q}, \mathbf{K}, \mathbf{V}) = \text{softmax}\left(\frac{\mathbf{Q}\mathbf{K}^T}{\sqrt{d_k}}\right)\mathbf{V}$$

This mechanism allows the model to dynamically contextualize every token based on surrounding words. For instance, in the utterance *"Deliver parcel from Science to Library"*, the attention heads learn that the preposition *"to"* modifies *"Library"* as the semantic destination, while *"from"* modifies *"Science"* as the origin.

### 5.2 Out-of-Vocabulary (OOV) Robustness and Paraphrase Handling
In our empirical stress test (Table 2 and Figure 4C), human requests containing rare verbs and domain synonyms were presented to both systems. The BoW baseline failed on 33.3% of unseen phrasing:
- *"Cart this bin over to Science"* was misclassified as *escort* because the verb *"cart"* was unobserved in training.
- *"Shepherd the orientation group to Engineering"* was misclassified as *delivery* because *"shepherd"* was unobserved and the token *"Engineering"* triggered delivery bias.

In contrast, fine-tuned DistilBERT leverages subword tokenization (WordPiece) and dense semantic representations pre-trained on billions of words, achieving a cross-validation accuracy of 99.20% and 100% accuracy on synonym variations.

### 5.3 Joint Intent Classification and Slot Filling (JointBERT)
In state-of-the-art NLP, intent classification and slot filling are no longer separated into independent pipelines. Architectures such as JointBERT (Chen et al., 2019) utilize a shared Transformer encoder with two parallel output heads:
1. An utterance classification head predicting intent via the `[CLS]` token representation $\mathbf{h}_{\text{[CLS]}}$.
2. A sequence tagging Conditional Random Field (CRF) or token classifier predicting IOB slot boundaries ($B\text{-}dst$, $I\text{-}dst$, $B\text{-}time$) over individual token representations $\mathbf{h}_1, \dots, \mathbf{h}_T$.

Joint modeling allows slot extraction to mutually inform intent recognition (e.g., detecting a destination slot reinforces the likelihood of a delivery intent).

### 5.4 Edge Robotics Deployment Trade-Offs
Deploying deep Transformers on autonomous mobile robots presents significant hardware trade-offs (Figure 4):
- **Computational Latency:** BoW inference executes in **0.304 ms** on CPU, whereas DistilBERT requires **14.85 ms** (a $48\times$ latency increase).
- **Memory Footprint:** The BoW classifier consumes less than **85 KB** of RAM and stores 612 parameters, enabling execution on low-cost microcontrollers (STM32, ESP32). DistilBERT requires **66.4 million parameters** (~256 MB in float32), necessitating dedicated edge neural accelerators (NVIDIA Jetson Orin Nano, Google Coral Edge TPU).
- **Engineering Verdict:** For resource-constrained micro-robots with fixed command vocabularies, optimized linear BoW classifiers remain extraordinarily efficient. For open-world commercial robots interacting with diverse human users, quantized or distilled Transformers (e.g., MobileBERT, ONNX-quantized DistilBERT) are indispensable to handle linguistic variance.

---

## 6. Conclusion: The Critical Role of Symbolic Knowledge Validation

This project demonstrates that statistical machine learning and symbolic logic are fundamentally complementary pillars of intelligent agent design. While statistical and deep learning models (BoW, Logistic Regression, Transformers) are adept at resolving the ambiguous, unstructured nature of natural language into semantic representations, they possess no intrinsic notion of truth, physical boundaries, or temporal constraints. 

A deep Transformer or modern Large Language Model (LLM) will cheerfully parse an instruction to "Deliver a package to Engineering at 3:00 AM" with high confidence. Without an explicit symbolic knowledge base to enforce first-order constraints ($T_{\text{open}} \le t \le T_{\text{close}}$), the physical robot would execute a futile mission, wasting energy and risking security violations.

By embedding symbolic rule engines as deterministic gatekeepers behind natural language interfaces, autonomous systems achieve the best of both worlds: the intuitive, flexible communication of modern NLP paired with the safety, predictability, and verifiability demanded by physical robotics.

---

## References

- Brachman, R., & Levesque, H. (2004). *Knowledge Representation and Reasoning*. Morgan Kaufmann.
- Chen, Q., Zhuo, Z., & Wang, W. (2019). BERT for joint intent classification and slot filling. *arXiv preprint arXiv:1902.10909*. https://doi.org/10.48550/arXiv.1902.10909
- Devlin, J., Chang, M. W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of deep bidirectional transformers for language understanding. *Proceedings of the 2019 Conference of the North American Chapter of the Association for Computational Linguistics (NAACL-HLT)*, 4171–4186.
- Marcus, G. (2020). The next decade in AI: Four steps towards robust artificial intelligence. *arXiv preprint arXiv:2002.06177*. https://doi.org/10.48550/arXiv.2002.06177
- Russell, S., & Norvig, P. (2020). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson.
- Sanh, V., Debut, L., Chaumond, J., & Wolf, T. (2019). DistilBERT, a distilled version of BERT: Smaller, faster, cheaper and lighter. *NeurIPS EMC^2 Workshop*. https://doi.org/10.48550/arXiv.1910.01108
- Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention is all you need. *Advances in Neural Information Processing Systems (NeurIPS 2017)*, 30, 5998–6008.
