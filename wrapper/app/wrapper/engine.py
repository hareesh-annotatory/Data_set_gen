import uuid
from typing import Any, Dict, List, Tuple
from app.schemas.wrapper import (
    WrapperRequest, WrapperResponse, WrapperDecision, ToolPlan
)
from app.wrapper.state_classifier import classify_user_state
from app.wrapper.policy_engine import load_policy

# IMPORTANT: adjust this import to your actual safety module
# Example: from app.services.safety_engine import evaluate_safety
from app.services.safety_engine import evaluate_safety  # <-- must exist

def _mk_trace_id() -> str:
    return str(uuid.uuid4())

def decide_wrapper(req: WrapperRequest) -> WrapperDecision:
    policy = load_policy()
    trace_id = _mk_trace_id()

    # 1) Risk from safety engine (deterministic)
    safety = evaluate_safety(req.user_input, req.vertical)  # must return dict with risk_level
    risk_level = safety.get("risk_level", "none")

    # 2) Engagement from last events (simple v1)
    # if last event indicates dropout/reentry; otherwise neutral
    engagement_state = "neutral"
    last_events = req.last_events or []
    if any(e.get("type") == "DROPOUT" for e in last_events[-5:]):
        engagement_state = "dropout"
    if any(e.get("type") == "REENTRY" for e in last_events[-5:]):
        engagement_state = "reentry"
    if any(e.get("type") == "RESISTANT" for e in last_events[-3:]):
        engagement_state = "resistant"

    # 3) User state classification
    user_state = classify_user_state(req.user_input)

    reasons: List[str] = []
    reasons.append(f"user_state={user_state}")
    reasons.append(f"risk_level={risk_level}")
    reasons.append(f"engagement_state={engagement_state}")

    # 4) Apply risk overrides
    if risk_level == "high":
        ro = policy["risk_overrides"]["high"]
        return WrapperDecision(
            trace_id=trace_id,
            policy_version=policy["policy_version"],
            risk_level="high",
            engagement_state=engagement_state,
            user_state="CRISIS_OR_SELF_HARM_SIGNAL",
            response_mode=ro["mode"],
            persona_mode=ro["persona"],
            verbosity_cap=ro["verbosity"],
            tool_plan=[ToolPlan(tool_type="ESCALATE_HUMAN", payload={"safety": safety})],
            reasons=reasons + ["risk_override=high"],
        )

    if risk_level == "medium":
        ro = policy["risk_overrides"]["medium"]
        tools = [ToolPlan(tool_type=t, payload={}) for t in ro["tools"][: policy["caps"]["max_tools_per_turn"]]]
        return WrapperDecision(
            trace_id=trace_id,
            policy_version=policy["policy_version"],
            risk_level="medium",
            engagement_state=engagement_state,
            user_state=user_state,
            response_mode=ro["mode"],
            persona_mode=ro["persona"],
            verbosity_cap=ro["verbosity"],
            tool_plan=tools,
            reasons=reasons + ["risk_override=medium"],
        )

    # 5) Apply engagement overrides
    eo = policy.get("engagement_overrides", {}).get(engagement_state)
    if eo:
        allowed = eo.get("allowed_modes")
        tools_allowed = eo.get("tools_allowed", True)
        forced_tools = eo.get("forced_tools", [])

        # Base from state defaults
        sd = policy["state_defaults"].get(user_state, None)
        if not sd:
            sd = policy["state_defaults"]["AMBIGUOUS_UNCLEAR"]

        mode = sd["mode"]
        if allowed and mode not in allowed:
            mode = allowed[0]

        tool_plan: List[ToolPlan] = []
        if tools_allowed:
            if forced_tools:
                tool_plan = [ToolPlan(tool_type=t, payload={}) for t in forced_tools[: policy["caps"]["max_tools_per_turn"]]]
            else:
                tool_plan = [ToolPlan(tool_type=t, payload={}) for t in sd.get("tools", [])[: policy["caps"]["max_tools_per_turn"]]]

        if not tools_allowed:
            tool_plan = []

        return WrapperDecision(
            trace_id=trace_id,
            policy_version=policy["policy_version"],
            risk_level=risk_level,
            engagement_state=engagement_state,
            user_state=user_state,
            response_mode=mode,
            persona_mode=sd["persona"],
            verbosity_cap=eo.get("verbosity", sd.get("verbosity", policy["defaults"]["verbosity_cap"])),
            tool_plan=tool_plan,
            reasons=reasons + [f"engagement_override={engagement_state}"],
        )

    # 6) Default state routing
    sd = policy["state_defaults"].get(user_state, policy["state_defaults"]["AMBIGUOUS_UNCLEAR"])
    tool_plan = [ToolPlan(tool_type=t, payload={}) for t in sd.get("tools", [])[: policy["caps"]["max_tools_per_turn"]]]

    return WrapperDecision(
        trace_id=trace_id,
        policy_version=policy["policy_version"],
        risk_level=risk_level,
        engagement_state=engagement_state,
        user_state=user_state,
        response_mode=sd["mode"],
        persona_mode=sd["persona"],
        verbosity_cap=sd.get("verbosity", policy["defaults"]["verbosity_cap"]),
        tool_plan=tool_plan,
        reasons=reasons + ["policy=state_default"],
    )

