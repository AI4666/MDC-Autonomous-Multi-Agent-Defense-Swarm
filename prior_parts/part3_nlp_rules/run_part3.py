"""
run_part3.py - Main Integration Pipeline for Part 3 NLP & Knowledge Representation
Executes end-to-end processing:
  1. Loads dataset from data/nlp/requests.csv
  2. Trains IntentClassifier baseline
  3. Parses semantic slots (time, source, destination, item)
  4. Validates constraints with logical rule base (R1, R2, R3)
  5. Serializes structured JSON output to src/part3_nlp_interface/nlp_outputs.json
"""

import os
import csv
import json
from intent_baseline import IntentClassifier
from slots import parse_slots
from rules import check_rules

# Determine script and workspace paths
script_dir = os.path.dirname(os.path.abspath(__file__))

# Locate requests.csv (check local data folder first, then parent)
csv_candidates = [
    os.path.join(script_dir, "data", "nlp", "requests.csv"),
    os.path.join("data", "nlp", "requests.csv"),
    os.path.join(script_dir, "..", "data", "nlp", "requests.csv")
]

csv_path = None
for p in csv_candidates:
    if os.path.exists(p):
        csv_path = p
        break

if not csv_path:
    raise FileNotFoundError("Could not locate data/nlp/requests.csv")

texts, labels, raw_rows = [], [], []
with open(csv_path, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        texts.append(row["utterance"])
        labels.append(row["intent"])
        raw_rows.append(row)

# 1. Train Intent Classifier
clf = IntentClassifier()
clf.fit(texts, labels)

# 2. Process utterances through NLP & Knowledge Validation Pipeline
outputs = []
valid_count = 0
invalid_count = 0

print("=" * 80)
print("PART 3: NATURAL LANGUAGE PROCESSING & LOGICAL KNOWLEDGE REPRESENTATION")
print("=" * 80)
print(f"Loaded {len(texts)} utterances from: {csv_path}")
print(f"Trained IntentClassifier baseline on classes: {list(set(labels))}\n")
print(f"{'Utterance':<50} | {'Intent':<10} | {'Valid':<5} | Status / Rule")
print("-" * 80)

for idx, t in enumerate(texts):
    intent = clf.predict([t])[0]
    slots = parse_slots(t)
    ok, msg = check_rules(intent, slots)
    
    if ok:
        valid_count += 1
    else:
        invalid_count += 1
        
    outputs.append({
        "text": t,
        "intent": intent,
        "slots": slots,
        "valid": ok,
        "msg": msg
    })
    
    status_summary = "VALID (OK)" if ok else msg.split(":")[0]
    print(f"{t[:48]:<50} | {intent:<10} | {str(ok):<5} | {status_summary}")

print("-" * 80)
print(f"Total Requests: {len(outputs)} | Validated: {valid_count} | Flagged/Rejected: {invalid_count}")
print("=" * 80)

# 3. Save Structured JSON Outputs
output_rel_path = os.path.join("src", "part3_nlp_interface", "nlp_outputs.json")
output_abs_path = os.path.join(script_dir, output_rel_path)

for target_dir in [os.path.dirname(output_abs_path), os.path.dirname(output_rel_path)]:
    if target_dir:
        os.makedirs(target_dir, exist_ok=True)

# Write output file
with open(output_abs_path, "w", encoding="utf-8") as f:
    json.dump(outputs, f, indent=2)

if os.path.abspath(output_rel_path) != os.path.abspath(output_abs_path):
    with open(output_rel_path, "w", encoding="utf-8") as f:
        json.dump(outputs, f, indent=2)

print(f"\nSuccessfully generated structured outputs at:\n  -> {output_abs_path}")

# 4. Generate Downstream Robot Dispatch Schedule (for integration with Part 1/Part 2)
dispatchable_jobs = []
for idx, o in enumerate(outputs):
    if o["valid"]:
        job = {
            "job_id": f"JOB_{idx+1:03d}",
            "intent": o["intent"],
            "source": o["slots"].get("source", "Campus Central Depot"),
            "destination": o["slots"].get("destination", o["slots"].get("building", "Unknown")),
            "scheduled_time": o["slots"].get("time", "ASAP"),
            "time_24h": o["slots"].get("time_24h"),
            "payload": o["slots"].get("item", "standard cargo"),
            "execution_status": "READY_FOR_DISPATCH"
        }
        dispatchable_jobs.append(job)

dispatch_path = os.path.join(os.path.dirname(output_abs_path), "downstream_dispatch_jobs.json")
with open(dispatch_path, "w", encoding="utf-8") as f:
    json.dump(dispatchable_jobs, f, indent=2)

print(f"Generated downstream robotic dispatch queue ({len(dispatchable_jobs)} valid jobs) at:\n  -> {dispatch_path}")
