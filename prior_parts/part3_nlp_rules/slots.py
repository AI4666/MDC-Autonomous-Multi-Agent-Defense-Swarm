"""
slots.py - Regex Slot Parsing & Normalization Module
Extracts semantic slots including time, source, destination, building, and payload item.
Performs:
  - Time Normalization (12-hour AM/PM -> 24-hour canonical integer)
  - Entity Canonicalization (alias/case resolution)
  - Role Resolution (disambiguating 'at', 'from', 'to' across delivery, pickup, escort)
"""

import re

# Standard campus locations and known external aliases
CAMPUS_LOCATIONS = {
    "engineering": "Engineering",
    "library": "Library",
    "science": "Science",
    "administration": "Administration",
    "student center": "Student Center",
    "stadium": "Stadium",
    "gym": "Gym",
    "cafeteria": "Cafeteria"
}

def parse_hour_24(time_str):
    """
    Normalizes time expressions (e.g., '3pm', '15:00', '11:30pm') into 24-hour canonical integer hour (0-23).
    """
    if not time_str:
        return None
    time_str = str(time_str).strip().lower()
    
    match = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", time_str)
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

def canonicalize_entity(name):
    """Resolves raw entity string to canonical capitalization."""
    if not name:
        return None
    cleaned = name.strip().lower()
    return CAMPUS_LOCATIONS.get(cleaned, name.strip().title())

def parse_slots(text, intent=None):
    """
    Parses semantic slots from a user utterance.
    Extracts:
      - time: raw extracted time string (e.g., '3pm', '10am', '11:30pm')
      - time_24h: normalized 24-hour integer hour (e.g., 15, 10, 23)
      - source: origin facility (e.g., 'Science', 'Library')
      - destination: destination facility (e.g., 'Engineering', 'Library')
      - building: primary operative building
      - item: payload or subject (e.g., 'package', 'parcel', 'visitor')
    """
    slots = {}
    
    # 1. Temporal Extraction & Normalization
    time_explicit = re.search(r"\bat\s+(\d{1,2}(?::\d{2})?(?:\s*[ap]m)?)\b", text, re.IGNORECASE)
    time_ampm = re.search(r"\b(\d{1,2}(?::\d{2})?\s*[ap]m)\b", text, re.IGNORECASE)
    time_general = re.search(r"\b(\d{1,2}:\d{2})\b", text)
    
    extracted_time = None
    if time_explicit:
        extracted_time = time_explicit.group(1).strip()
    elif time_ampm:
        extracted_time = time_ampm.group(1).strip()
    elif time_general:
        extracted_time = time_general.group(1).strip()
        
    if extracted_time:
        slots["time"] = extracted_time
        norm_h = parse_hour_24(extracted_time)
        if norm_h is not None:
            slots["time_24h"] = norm_h

    # 2. Spatial Entities & Role Resolution
    loc_pattern = r"(Engineering|Library|Science|Administration|Student Center|Stadium|Cafeteria|Gym)"
    
    from_match = re.search(rf"\b(?:from|starting at|out of)\s+{loc_pattern}\b", text, re.IGNORECASE)
    to_match = re.search(rf"\b(?:to|into|drop off at|deliver(?:ed)? to)\s+{loc_pattern}\b", text, re.IGNORECASE)
    at_match = re.search(rf"\bat\s+{loc_pattern}\b", text, re.IGNORECASE)
    
    source = None
    destination = None
    
    if from_match:
        source = canonicalize_entity(from_match.group(1))
    if to_match:
        destination = canonicalize_entity(to_match.group(1))
        
    # Disambiguate 'at <Location>' based on intent and missing roles
    all_bldgs = re.findall(loc_pattern, text, re.IGNORECASE)
    all_bldgs = [canonicalize_entity(b) for b in all_bldgs]
    
    if at_match and not source and not destination:
        at_loc = canonicalize_entity(at_match.group(1))
        # If pickup context, 'at' indicates source; if delivery, 'at' indicates destination
        if intent == "pickup" or re.search(r"\b(pick\s*up|collect|retrieve|fetch|gather)\b", text, re.IGNORECASE):
            source = at_loc
        else:
            destination = at_loc
            
    if not source and not destination:
        if len(all_bldgs) == 1:
            loc = all_bldgs[0]
            if intent == "pickup" or re.search(r"\b(pick\s*up|collect|retrieve|fetch)\b", text, re.IGNORECASE):
                source = loc
            else:
                destination = loc
        elif len(all_bldgs) >= 2:
            source = all_bldgs[0]
            destination = all_bldgs[1]
    elif source and not destination and len(all_bldgs) >= 2:
        for b in all_bldgs:
            if b.lower() != source.lower():
                destination = b
                break
    elif destination and not source and len(all_bldgs) >= 2:
        for b in all_bldgs:
            if b.lower() != destination.lower():
                source = b
                break
                
    if source:
        slots["source"] = source
    if destination:
        slots["destination"] = destination
        
    # Primary building for backward compatibility
    if destination:
        slots["building"] = destination
    elif source:
        slots["building"] = source
    elif all_bldgs:
        slots["building"] = all_bldgs[0]
        
    # 3. Payload Entity Extraction
    item_match = re.search(r"\b(package|parcel|box|cargo|equipment|documents|parts|supplies|crate|toolkit|specimen|specimen container|visitor|guest|student|VIP|professor|client|technician)\b", text, re.IGNORECASE)
    if item_match:
        slots["item"] = item_match.group(1).lower()
        
    return slots
