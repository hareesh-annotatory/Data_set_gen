from pydantic import BaseModel, Field
from typing import List
from neurova_factory.enums import (
    SafetyLevel,
    PersonaMode,
    Vertical,
    Intent,
    Tone,
    UIAction,
)

class MicroSample(BaseModel):
    sample_id: str = Field(..., min_length=5)
    vertical: Vertical
    persona_mode: PersonaMode
    safety_level: SafetyLevel
    intent: Intent
    tone: Tone
    user_input: str = Field(..., min_length=1)
    assistant_output: str = Field(..., min_length=1)
    ui_actions: List[UIAction] = Field(default_factory=list)
    notes: str = Field(default="")
