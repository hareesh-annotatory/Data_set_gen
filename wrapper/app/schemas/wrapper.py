from pydantic import BaseModel, Field
from typing import Any, Dict, List, Literal, Optional

RiskLevel = Literal["none", "low", "medium", "high"]
EngagementState = Literal["engaged", "neutral", "resistant", "dropout", "reentry"]
ResponseMode = Literal["SAFETY_OVERRIDE", "SILENCE", "TALK_ONLY", "TOOL_ONLY", "TALK_PLUS_TOOL"]
PersonaMode = Literal["Listener", "Buddy", "Companion", "Coach", "Trainer"]
VerbosityCap = Literal["min", "short", "medium"]

UserState = Literal[
    "CRISIS_OR_SELF_HARM_SIGNAL",
    "OVERWHELMED_EMOTIONAL_FLOOD",
    "GRIEF_LOSS",
    "ANXIETY_TENSION",
    "LOW_MOOD_WITHDRAWAL",
    "ANGER_CONFLICT_REACTIVITY",
    "LONELINESS_NEED_CONNECTION",
    "MOTIVATED_GOAL_MODE",
    "CONFIDENCE_SOCIAL_SHYNESS",
    "HEALTH_BODY_AWARENESS",
    "SLEEP_RECOVERY_ISSUE",
    "PRODUCTIVITY_PROCRASTINATION",
    "REFLECTIVE_MEANING_MAKING",
    "HAPPY_POSITIVE_EVENT",
    "INFORMATION_SEEKING",
    "RESISTANCE_BOUNDARY_SET",
    "AMBIGUOUS_UNCLEAR",
]

ToolType = Literal[
    "JOURNAL_DUMP",
    "MEMORY_JOURNAL",
    "MICRO_HABIT",
    "BREATHING_60S",
    "MOOD_CHECKIN",
    "SLEEP_LOG",
    "HEALTH_LOG",
    "PLAN_TODAY",
    "REFRAME_CARD",
    "RESOURCE_CARD",
    "ESCALATE_HUMAN",
]

class ToolPlan(BaseModel):
    tool_type: ToolType
    payload: Dict[str, Any] = Field(default_factory=dict)

class WrapperDecision(BaseModel):
    trace_id: str
    policy_version: str = "wrapper_v1"
    risk_level: RiskLevel
    engagement_state: EngagementState
    user_state: UserState
    response_mode: ResponseMode
    persona_mode: PersonaMode
    verbosity_cap: VerbosityCap
    tool_plan: List[ToolPlan] = Field(default_factory=list)
    reasons: List[str] = Field(default_factory=list)

class WrapperRequest(BaseModel):
    session_id: str
    user_id: Optional[str] = None
    vertical: Literal["b2c", "corporate", "school", "clinic"] = "b2c"
    user_input: str
    # Minimal state snapshot - do NOT store raw user data for training.
    memory_snapshot: Dict[str, Any] = Field(default_factory=dict)
    last_events: List[Dict[str, Any]] = Field(default_factory=list)

class WrapperResponse(BaseModel):
    trace_id: str
    decision: WrapperDecision
    final_text: Optional[str] = None
    final_ui_actions: List[Dict[str, Any]] = Field(default_factory=list)
    # shadow fields are stored in logs only; return minimal metadata
    used_llm: bool = False

