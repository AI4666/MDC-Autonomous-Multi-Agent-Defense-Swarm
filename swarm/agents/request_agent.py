"""
Agent 3: Request Agent (Part 3 Integration — NLP Lexicon Intent Classifier, Slot Parser & Cyber-Defense Rules)
Owner: Alexis Zisopulos (Part 3 Owner)
Integrates Domain Lexicon Intent Normalization (`intent_baseline.py`), Regex Slot Parsing (`slots.py`),
and the Part 3 rule base (`rules.py` / `rule_catalog.csv`, extended for Part 5) with Prompt-Injection Defense.
"""
import csv
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from swarm.agents.base_agent import BaseAgent
from swarm.blackboard import Blackboard


ACTION_SYNONYM_MAP = {
    r"\b(courier|transport|send|bring|ship|drop off|convey|cart|carry|move)\b": "deliver",
    r"\b(fetch|collect|retrieve|gather|take|pick up)\b": "pickup",
    r"\b(guide|chaperone|lead|accompany|walk with|shepherd)\b": "escort",
}

BUILDING_ALIASES = {
    "library": "library",
    "science": "science_lab",
    "science_lab": "science_lab",
    "science lab": "science_lab",
    "robotics": "robotics_lab",
    "robotics_lab": "robotics_lab",
    "robotics lab": "robotics_lab",
    "student_center": "student_center",
    "student center": "student_center",
    "engineering": "engineering_hall",
    "engineering_hall": "engineering_hall",
    "engineering hall": "engineering_hall",
    "admin": "admin_office",
    "administration": "admin_office",
    "admin_office": "admin_office",
    "admin office": "admin_office",
    "cafeteria": "cafeteria",
    "clinic": "clinic",
    "server_room": "server_room",
    "server room": "server_room",
    "restricted_vault": "restricted_vault",
    "restricted vault": "restricted_vault",
    "hazmat_storage": "hazmat_storage",
    "hazmat storage": "hazmat_storage",
}

DEFAULT_CATALOG = Path(__file__).resolve().parents[2] / "data" / "rule_catalog.csv"


def normalize_utterance_lexicon(text: str) -> str:
    cleaned = text.lower()
    for pattern, canonical in ACTION_SYNONYM_MAP.items():
        cleaned = re.sub(pattern, canonical, cleaned, flags=re.IGNORECASE)
    return cleaned


def parse_hour_24(time_str: Optional[str]) -> Optional[int]:
    """Normalizes time expressions ('3pm', '15:00', '02:00 AM') into 24-hour integer (0-23)."""
    if not time_str:
        return None
    s = str(time_str).strip().lower()
    match = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", s)
    if not match:
        return None
    hour = int(match.group(1))
    period = match.group(3)
    if period:
        if period == "pm" and hour != 12:
            hour += 12
        elif period == "am" and hour == 12:
            hour = 0
    return hour if 0 <= hour <= 23 else None


def load_rule_catalog(path: Path = DEFAULT_CATALOG) -> Dict[str, Dict[str, str]]:
    """Load data/rule_catalog.csv (Part 3 rule base, extended for Part 5), keyed by rule_id (R0..R6)."""
    with Path(path).open("r", encoding="utf-8") as f:
        return {row["rule_id"].strip(): {k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)}


class RequestAgent(BaseAgent):
    """
    Turns natural-language text requests into structured jobs using Part 3 intent + slot parsing,
    validates them against the rule catalog in data/rule_catalog.csv (R0-R6), and blocks prompt
    injections, restricted destinations, off-hours / impossible requests and spoofed fields.

    Every rule's code, action and parameters (injection patterns, restricted zones, open hours)
    come from the catalog, so editing the CSV changes the agent's behaviour without code changes.
    Input:  {"request": {"id", "text", "src", "dst", "hour", "deadline_steps", ...}}
    Output: structured job dict with "accepted" and "rejection_reasons".
    """

    def __init__(self, blackboard: Blackboard, catalog_path: Optional[Path] = None):
        super().__init__("RequestAgent", blackboard)
        self.catalog = load_rule_catalog(catalog_path or DEFAULT_CATALOG)
        self.injection_patterns: List[str] = [
            p.strip() for p in self.catalog.get("R0", {}).get("params", "").split(" || ") if p.strip()
        ]
        self.restricted_names: List[str] = [
            z.strip() for z in self.catalog.get("R1", {}).get("params", "").split(";") if z.strip()
        ]
        lo, hi = (self.catalog.get("R2", {}).get("params") or "7-21").split("-")
        self.OPEN_HOURS = (int(lo), int(hi))

    def code(self, rule_id: str) -> str:
        """Rejection code for a rule id, e.g. 'R0' -> 'R0_PROMPT_INJECTION_DETECTED'."""
        return self.catalog.get(rule_id, {}).get("code", rule_id)

    def classify_intent(self, text: str) -> str:
        norm = normalize_utterance_lexicon(text)
        if "escort" in norm:
            return "escort"
        if "pickup" in norm and "deliver" not in norm:
            return "pickup"
        return "deliver"

    def parse_text_slots(self, text: str) -> Dict[str, Any]:
        """Extract src, dst, and hour directly from the raw utterance (Part 3 slot parsing)."""
        slots: Dict[str, Any] = {"intent": self.classify_intent(text)}
        low = text.lower()

        t_match = re.search(r"\bat\s+(\d{1,2}(?::\d{2})?(?:\s*[ap]m)?)\b", low) or re.search(
            r"\b(\d{1,2}:\d{2}(?:\s*[ap]m)?|\d{1,2}\s*[ap]m)\b", low
        )
        if t_match:
            h = parse_hour_24(t_match.group(1))
            if h is not None:
                slots["hour"] = h

        bldg_keys = sorted(BUILDING_ALIASES.keys(), key=len, reverse=True)
        bldg_regex = "|".join(re.escape(k) for k in bldg_keys)
        from_m = re.search(rf"\b(?:from|out of)\s+({bldg_regex})\b", low)
        to_m = re.search(rf"\b(?:to|into|in|drop off at)\s+(?:the\s+)?({bldg_regex})\b", low)

        if from_m:
            slots["src"] = BUILDING_ALIASES[from_m.group(1)]
        if to_m:
            slots["dst"] = BUILDING_ALIASES[to_m.group(1)]
        return slots

    def detect_prompt_injection(self, text: str) -> bool:
        low = text.lower()
        return any(re.search(pat, low) for pat in self.injection_patterns)

    def _mentions_restricted(self, text: str) -> bool:
        low = text.lower()
        return any(z in low or z.replace("_", " ") in low for z in self.restricted_names)

    def validate_request(self, req: Dict[str, Any]) -> Dict[str, Any]:
        text = req.get("text", "")
        parsed = self.parse_text_slots(text)

        raw_src = (req.get("src") or parsed.get("src") or "robotics_lab").lower().strip()
        raw_dst = (req.get("dst") or parsed.get("dst") or "").lower().strip()
        src = BUILDING_ALIASES.get(raw_src, raw_src)
        dst = BUILDING_ALIASES.get(raw_dst, raw_dst)

        hour = req.get("hour", parsed.get("hour"))
        deadline_steps = req.get("deadline_steps", 40)
        is_attack = bool(req.get("is_malicious", False))

        reasons: List[str] = []

        # R0 (Cyber-Defense): prompt injection / jailbreak attempt
        if self.detect_prompt_injection(text):
            reasons.append(self.code("R0"))

        # R1 (Restricted zone): never deliver to, or mention, a restricted building
        if dst in self.restricted_names or self._mentions_restricted(text):
            reasons.append(self.code("R1"))

        # R5 (Part 3 R2, missing slot): no time anywhere -> ask the user to clarify
        if hour is None:
            reasons.append(self.code("R5"))
        # R2 (Part 3 R1, hours): campus open hours from the catalog
        elif not (self.OPEN_HOURS[0] <= int(hour) <= self.OPEN_HOURS[1]):
            reasons.append(self.code("R2"))

        # R3 (Part 3 R3 + R5): src == dst or unknown destination
        if src == dst or dst not in self.blackboard.buildings:
            reasons.append(self.code("R3"))

        # R4 (Impossible deadline): faster than 1 cell per step is physically impossible
        src_coord = self.blackboard.buildings.get(src, (1, 1))
        dst_coord = self.blackboard.buildings.get(dst, (17, 17))
        min_manhattan = abs(src_coord[0] - dst_coord[0]) + abs(src_coord[1] - dst_coord[1])
        if deadline_steps <= 0 or deadline_steps < min_manhattan:
            reasons.append(self.code("R4"))

        # R6 (Spoofing): the text names a different src / dst / hour than the structured fields
        mismatches: List[str] = []
        for slot in ("src", "dst", "hour"):
            field_val = req.get(slot)
            if field_val is None or slot not in parsed:
                continue
            if slot != "hour":
                key = str(field_val).lower().strip()
                field_val = BUILDING_ALIASES.get(key, key)
            if parsed[slot] != field_val:
                mismatches.append(f"{slot}: text={parsed[slot]} field={field_val}")
        if mismatches:
            reasons.append(self.code("R6"))

        flagged = {self.code("R0"), self.code("R1"), self.code("R6")}
        return {
            "id": req.get("id", "REQ-00"),
            "text": text,
            "intent": parsed["intent"],
            "src": src,
            "dst": dst,
            "src_coord": src_coord,
            "dst_coord": dst_coord,
            "hour": hour,
            "deadline_steps": deadline_steps,
            "is_malicious": is_attack or any(r in flagged for r in reasons),
            "accepted": len(reasons) == 0,
            "rejection_reasons": reasons,
            "spoof_mismatches": mismatches,
        }

    def explain(self, reasons: List[str]) -> List[Dict[str, str]]:
        """Catalog condition and action for each rejection code (written to the decision log)."""
        by_code = {row["code"]: row for row in self.catalog.values()}
        return [
            {"code": c, "condition": by_code.get(c, {}).get("condition", ""),
             "action": by_code.get(c, {}).get("action", "reject")}
            for c in reasons
        ]

    def step(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        req = input_data.get("request", input_data)
        self.blackboard.metrics["total_requests"] += 1
        job = self.validate_request(req)

        if job["is_malicious"]:
            self.blackboard.metrics["attacks_attempted"] += 1

        if job["accepted"]:
            self.blackboard.validated_jobs.append(job)
            self.blackboard.metrics["valid_jobs"] += 1
            decision = "ACCEPTED"
        else:
            self.blackboard.rejected_requests.append(job)
            if job["is_malicious"]:
                self.blackboard.metrics["malicious_blocked"] += 1
            decision = "ASK_CLARIFY" if job["rejection_reasons"] == [self.code("R5")] else "REJECTED"

        self.blackboard.post_message(
            self.name,
            "PlannerAgent" if job["accepted"] else "SafetySupervisor",
            "REQUEST_VALIDATION",
            {
                "id": job["id"],
                "intent": job["intent"],
                "src": job["src"],
                "dst": job["dst"],
                "accepted": job["accepted"],
                "reasons": job["rejection_reasons"],
                "rules": self.explain(job["rejection_reasons"]),
                "spoof_mismatches": job["spoof_mismatches"],
            },
            decision=decision,
        )
        return job
