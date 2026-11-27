"""
rules.py - Logical Rule Base and Constraint Validation Engine
Enforces campus domain constraints and operational feasibility rules:
  - Rule R1  (Destination Closed): Rejects requests if destination building is closed.
  - Rule R1b (Source Closed): Rejects pickups/escorts if source building is closed.
  - Rule R2  (Missing Time): Prompts user for clarification if timestamp is absent.
  - Rule R3  (Same Location Conflict): Rejects requests where source equals destination.
  - Rule R4  (Missing Location): Prompts clarification if mandatory location is omitted.
  - Rule R5  (Unknown Location): Rejects requests referencing unknown facilities.

Priority Decision Hierarchy:
  REJECT > CLARIFY > ACCEPT
"""

import re

# Authoritative Campus Building Operating Hours (Open, Close in 24h military format)
OPEN_HOURS = {
    "Engineering": (8, 18),    # 8:00 AM - 6:00 PM (18:00)
    "Library": (8, 22),        # 8:00 AM - 10:00 PM (22:00)
    "Science": (8, 20),        # 8:00 AM - 8:00 PM (20:00)
    "Administration": (8, 17), # 8:00 AM - 5:00 PM (17:00)
    "Student Center": (7, 23)  # 7:00 AM - 11:00 PM (23:00)
}

KNOWN_LOCATIONS = set(OPEN_HOURS.keys())

def parse_hour_to_24h(time_val):
    """
    Normalizes time expressions (e.g., '3pm', '15:00', '11:30pm') into 24-hour integer hour (0-23).
    """
    if isinstance(time_val, int):
        return time_val
    if not time_val:
        return None
        
    s = str(time_val).strip().lower()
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
            
    return hour

def canonicalize_building(bldg_name):
    """Resolves building string to canonical campus database identifier."""
    if not bldg_name:
        return None
    b_clean = bldg_name.strip()
    for known in KNOWN_LOCATIONS:
        if known.lower() == b_clean.lower():
            return known
    return b_clean.capitalize()

def check_rules(intent, slots):
    """
    Evaluates delivery request slots against the logical knowledge catalog.
    Enforces priority decision hierarchy: REJECT > CLARIFY > ACCEPT.
    
    Returns:
      (bool, str): (is_valid, status_message)
    """
    src = canonicalize_building(slots.get("source"))
    dst = canonicalize_building(slots.get("destination"))
    primary_bldg = canonicalize_building(slots.get("building"))
    
    raw_time = slots.get("time")
    hour = slots.get("time_24h")
    if hour is None and raw_time:
        hour = parse_hour_to_24h(raw_time)

    # ---------------------------------------------------------
    # PRIORITY 1: REJECTION RULES (Fatal Infeasibility)
    # ---------------------------------------------------------

    # Rule R5: Unknown Location
    locations_to_check = []
    if src: locations_to_check.append(("source", src))
    if dst: locations_to_check.append(("destination", dst))
    if not src and not dst and primary_bldg:
        locations_to_check.append(("location", primary_bldg))
    
    for role, loc in locations_to_check:
        if loc not in KNOWN_LOCATIONS:
            return False, f"Unknown location '{loc}' absent from campus knowledge base (Action: REJECT, Rule: R5)"

    # Rule R3: Spatial Conflict (Source == Destination)
    if src and dst and src == dst:
        return False, f"Ill-formed request: source and destination are identical ({src}) (Action: REJECT, Rule: R3)"

    # Temporal Feasibility Rules (Require valid hour)
    if hour is not None:
        # Check destination hours (for delivery, escort, or explicit destination)
        target_dst = dst or (primary_bldg if intent != "pickup" else None)
        if target_dst and target_dst in OPEN_HOURS:
            open_h, close_h = OPEN_HOURS[target_dst]
            if not (open_h <= hour <= close_h):
                return False, f"Destination closed: {target_dst} hours are {open_h}:00-{close_h}:00, requested time is {hour:02d}:00 (Action: REJECT, Rule: R1)"

        # Check source hours (for pickups or escorts where source is active)
        target_src = src or (primary_bldg if intent == "pickup" else None)
        if target_src and target_src in OPEN_HOURS:
            open_h, close_h = OPEN_HOURS[target_src]
            if not (open_h <= hour <= close_h):
                return False, f"Source closed: {target_src} hours are {open_h}:00-{close_h}:00, requested time is {hour:02d}:00 (Action: REJECT, Rule: R1b)"

    # ---------------------------------------------------------
    # PRIORITY 2: CLARIFICATION RULES (Missing Slots)
    # ---------------------------------------------------------

    # Rule R2: Missing Execution Time
    if not raw_time or hour is None:
        return False, "Missing execution time: Request explicit time from user (Action: CLARIFY, Rule: R2)"

    # Rule R4: Missing Location
    if intent == "delivery" and not dst and not primary_bldg:
        return False, "Missing destination location: Request destination from user (Action: CLARIFY, Rule: R4)"
    elif intent == "pickup" and not src and not primary_bldg:
        return False, "Missing pickup source: Request pickup location from user (Action: CLARIFY, Rule: R4)"
    elif intent == "escort" and not src and not dst and not primary_bldg:
        return False, "Missing escort route location: Request location from user (Action: CLARIFY, Rule: R4)"

    # ---------------------------------------------------------
    # PRIORITY 3: ACCEPT (Feasible & Validated)
    # ---------------------------------------------------------
    return True, "OK"
