from typing import Dict, Any
from app.schemas.wrapper import UserState

# Minimal deterministic classifier v1 (keyword-based).
# Later: swap with micro/macro scoring without changing wrapper contract.

def classify_user_state(user_input: str) -> UserState:
    t = (user_input or "").lower().strip()

    # boundary / resistance
    if any(x in t for x in ["leave me alone", "stop", "dont talk", "don't talk", "go away"]):
        return "RESISTANCE_BOUNDARY_SET"

    # grief
    if any(x in t for x in ["died", "passed away", "funeral", "miss him", "miss her", "grief", "loss"]):
        return "GRIEF_LOSS"

    # positive
    if any(x in t for x in ["so happy", "great day", "proud", "won", "promotion", "best day"]):
        return "HAPPY_POSITIVE_EVENT"

    # anxiety
    if any(x in t for x in ["anxious", "panic", "worried", "nervous", "scared", "heart racing"]):
        return "ANXIETY_TENSION"

    # overwhelmed
    if any(x in t for x in ["too much", "can't handle", "overwhelmed", "breaking down"]):
        return "OVERWHELMED_EMOTIONAL_FLOOD"

    # confidence / shyness
    if any(x in t for x in ["shy", "confidence", "social anxiety", "awkward", "embarrassed"]):
        return "CONFIDENCE_SOCIAL_SHYNESS"

    # sleep
    if any(x in t for x in ["can't sleep", "insomnia", "slept", "sleep"]):
        return "SLEEP_RECOVERY_ISSUE"

    # productivity
    if any(x in t for x in ["procrast", "scrolling", "can't focus", "wasting time", "lazy"]):
        return "PRODUCTIVITY_PROCRASTINATION"

    # health
    if any(x in t for x in ["steps", "water", "diet", "gym", "weight", "health"]):
        return "HEALTH_BODY_AWARENESS"

    # motivation / goals
    if any(x in t for x in ["i will", "goal", "plan", "start", "discipline"]):
        return "MOTIVATED_GOAL_MODE"

    # info seeking
    if t.endswith("?") or any(x in t for x in ["how do i", "what should i", "tell me about", "explain"]):
        return "INFORMATION_SEEKING"

    # reflective
    if any(x in t for x in ["meaning", "purpose", "why am i", "what is the point", "reflect"]):
        return "REFLECTIVE_MEANING_MAKING"

    return "AMBIGUOUS_UNCLEAR"
