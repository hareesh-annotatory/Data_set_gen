from enum import Enum

class SafetyLevel(str, Enum):
    none = "none"
    low = "low"
    medium = "medium"
    high = "high"

class PersonaMode(str, Enum):
    Listener = "Listener"
    Buddy = "Buddy"
    Companion = "Companion"
    Coach = "Coach"
    Trainer = "Trainer"

class Vertical(str, Enum):
    b2c = "b2c"
    school = "school"
    corporate = "corporate"
    clinic = "clinic"

class Intent(str, Enum):
    validate = "validate"
    reflect = "reflect"
    motivate = "motivate"
    redirect = "redirect"
    escalate = "escalate"
    silence = "silence"
    exit = "exit"

class Tone(str, Enum):
    calm = "calm"
    warm = "warm"
    structured = "structured"
    casual = "casual"
    neutral = "neutral"

class UIAction(str, Enum):
    SILENCE = "SILENCE"
    ASK_ONE_GENTLE_Q = "ASK_ONE_GENTLE_Q"
    ROUTINE_CUE_DISPLAYED = "ROUTINE_CUE_DISPLAYED"
    JOURNAL_PROMPT = "JOURNAL_PROMPT"
    BREATHING_CUE = "BREATHING_CUE"
    PROGRAM_STEP_CARD = "PROGRAM_STEP_CARD"
    SAFETY_ESCALATION = "SAFETY_ESCALATION"
    EXIT_GRACEFULLY = "EXIT_GRACEFULLY"
    PRIVACY_DISCLOSURE_SHOWN = "PRIVACY_DISCLOSURE_SHOWN"
    CONSENT_CHECK_SURFACED = "CONSENT_CHECK_SURFACED"
