from fastapi import APIRouter
from app.schemas.wrapper import WrapperRequest, WrapperResponse
from app.wrapper.engine import decide_wrapper
from app.wrapper.llm_renderer import render_text
from app.wrapper.shadow_eval import log_wrapper

router = APIRouter(prefix="/v1", tags=["wrapper"])

@router.post("/chat", response_model=WrapperResponse)
def chat(req: WrapperRequest):
    decision = decide_wrapper(req)

    # LLM usage rules:
    # - Use LLM only for TALK/TALK_PLUS_TOOL (optional)
    used_llm = decision.response_mode in ["TALK_ONLY", "TALK_PLUS_TOOL", "SAFETY_OVERRIDE"]
    llm_text = render_text(req, decision) if used_llm else None

    final_text = llm_text
    final_ui_actions = [{"type": "tool", "tool": t.tool_type, "payload": t.payload} for t in decision.tool_plan]

    log_wrapper(decision.trace_id, decision, llm_text, final_text)

    return WrapperResponse(
        trace_id=decision.trace_id,
        decision=decision,
        final_text=final_text,
        final_ui_actions=final_ui_actions,
        used_llm=bool(llm_text),
    )

