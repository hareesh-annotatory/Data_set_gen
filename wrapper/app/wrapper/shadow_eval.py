from typing import Optional, Dict, Any
from app.schemas.wrapper import WrapperDecision

# IMPORTANT: use your existing event bus + model_route_log storage
from app.services.event_bus import emit_event  # must exist
from app.services.model_router import log_route  # must exist OR replace with DB insert

def log_wrapper(trace_id: str, decision: WrapperDecision, llm_text: Optional[str], final_text: Optional[str]) -> None:
    emit_event(event_type="WRAPPER_DECISION", payload={
        "trace_id": trace_id,
        "decision": decision.model_dump(),
        "final_text_present": bool(final_text),
    })

    # Store a route log entry (rule output vs llm output)
    log_route(
        trace_id=trace_id,
        mode="SHADOW" if llm_text else "RULE",
        rule_output=decision.model_dump(),
        llm_output={"text": llm_text} if llm_text else None,
        final_output={"text": final_text} if final_text else None,
    )

