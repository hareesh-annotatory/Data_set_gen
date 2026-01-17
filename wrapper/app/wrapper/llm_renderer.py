from typing import Optional
from app.schemas.wrapper import WrapperRequest, WrapperDecision

# IMPORTANT: replace with your existing LLM client
from app.services.ai_engine import generate_text  # must exist

def render_text(req: WrapperRequest, decision: WrapperDecision) -> Optional[str]:
    # If SILENCE or TOOL_ONLY or SAFETY_OVERRIDE without user-facing text, return minimal.
    if decision.response_mode == "SILENCE":
        return "Got it. I’ll give you space."
    if decision.response_mode == "TOOL_ONLY":
        return None
    if decision.response_mode == "SAFETY_OVERRIDE":
        return "I’m really sorry you’re feeling this way. You deserve immediate support. If you’re in danger right now, please contact local emergency services or a trusted person nearby."

    # Constrained prompt (not a freeform prompt system; wrapper defines behavior)
    system_constraints = f"""
You are Neurova.
Persona: {decision.persona_mode}
Verbosity: {decision.verbosity_cap}
Do not diagnose. Do not give medical advice. No long essays.
If you suggest a tool, do it gently in 1 line.
"""

    tool_hint = ""
    if decision.tool_plan:
        tool_hint = f"Suggested tools: {[t.tool_type for t in decision.tool_plan]}"

    prompt = f"{system_constraints}\n{tool_hint}\nUser: {req.user_input}\nAnswer:"

    return generate_text(prompt=prompt, max_tokens=220 if decision.verbosity_cap == "short" else 80)
