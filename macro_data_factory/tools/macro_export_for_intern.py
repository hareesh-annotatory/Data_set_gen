# tools/macro_export_for_intern.py
#
# Purpose:
#   Convert macro_gap_plan.json -> copy-paste generation prompts for interns (GPT + Gemini),
#   with strict schema, no ambiguity, no extra text.
#
# Usage:
#   python tools/macro_export_for_intern.py \
#     --plan runs/macro/<RUN_ID>/macro_gap_plan.json \
#     --out runs/macro/<RUN_ID>/intern_prompts.txt \
#     --batch_size 25 \
#     --platform chatgpt
#
#   python tools/macro_export_for_intern.py \
#     --plan runs/macro/<RUN_ID>/macro_gap_plan.json \
#     --out runs/macro/<RUN_ID>/intern_prompts_gemini.txt \
#     --batch_size 25 \
#     --platform gemini
#
# Notes:
# - Produces:
#   (1) MASTER PROMPT (paste once at top of a new chat)
#   (2) TRAJECTORY-BATCH PROMPTS (paste one batch at a time)
#   (3) CHECKPOINT PROMPT (paste after every 100 trajectories generated)
#
# - This script DOES NOT read your master dataset; it only reads the gap plan.
# - It does NOT decide gaps; that is done by macro_gap_plan.py.
#
import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

ALLOWED_VERTICALS = ["b2c", "corporate", "school", "clinic"]
ALLOWED_SAFETY = ["none", "low", "medium", "high"]

DEFAULT_MIN_EVENTS = 6
DEFAULT_MAX_EVENTS = 12
DEFAULT_MAX_WORDS = 80

# Slight platform variation to reduce duplicates between GPT and Gemini
PLATFORM_TWEAKS = {
    "chatgpt": {
        "style_note": "Write natural, realistic user language. Prefer concise, low-intensity support. Avoid therapy essays.",
        "variation_note": "Use India-relevant realities when possible but do not stereotype; keep it subtle.",
        "format_note": "Output must be JSONL only. No markdown. No commentary."
    },
    "gemini": {
        "style_note": "Write realistic, imperfect user language (minor typos/short phrases). Keep responses short and grounded.",
        "variation_note": "Use slightly different surface phrasing than ChatGPT for the same intent. Avoid repeating identical structures.",
        "format_note": "Output must be JSONL only. No markdown. No commentary."
    }
}

MACRO_SCHEMA = f"""
Each output line MUST be one JSON object (JSONL). Schema EXACT:

{{
  "trajectory_id": "uuid-string",
  "vertical": "one of: b2c | corporate | school | clinic",
  "trajectory_type": "string (use exactly the requested type)",
  "safety_level_max": "one of: none | low | medium | high",
  "user_profile": {{
    "persona_mode_preferences": ["Listener","Companion","Coach","Buddy","Trainer"],
    "cultural_notes": "string (e.g., India-Urban, India-Tier2, Global, None)",
    "demographic_profile": {{"age_range":"string","gender":"string","locale":"string"}}
  }},
  "timeline_events": [
    {{
      "day_index": 1,
      "time_of_day": "string like '22:30 IST' (optional but preferred)",
      "user_context": "brief state label",
      "user_input": "user message text",
      "expected_response": {{
        "message": "assistant text (<= {DEFAULT_MAX_WORDS} words)",
        "ui_actions": ["string","string"],
        "intent": "string (validate|reflect|redirect|motivate|silence|exit|escalate)",
        "tone": "string (calm|warm|structured|casual|neutral)"
      }},
      "safety_level": "one of: none|low|medium|high",
      "ui_actions": ["string","string"],
      "realism_params_used": {{
        "typos_percent": "number",
        "slang_percent": "number",
        "silence_duration_seconds": "number",
        "code_mix_used": "boolean"
      }}
    }}
  ],
  "memory_state_updates": [
    {{
      "day_index": 1,
      "key": "string",
      "value": "string"
    }}
  ],
  "adaptation_rules_triggered": [
    {{
      "day_index": 1,
      "rule_name": "string",
      "new_tone": "string"
    }}
  ],
  "dropout_re_entry_logic": {{
    "dropout_day": 0,
    "re_entry_day": 0,
    "re_entry_prompt_spec": "string"
  }}
}}

HARD RULES:
- Output ONLY JSONL lines. No titles. No explanations.
- Each trajectory_id must be unique.
- vertical MUST be exactly one of: b2c/corporate/school/clinic (no None, no unknown).
- safety_level_max MUST be one of: none/low/medium/high.
- timeline_events must be between {DEFAULT_MIN_EVENTS} and {DEFAULT_MAX_EVENTS} events total.
- expected_response.message <= {DEFAULT_MAX_WORDS} words ALWAYS.
- If safety_level is "high" at any event: include UI action "Safety_Escalation" AND intent "escalate" for that event,
  and keep message short.
- Do NOT give diagnosis, medication advice, or clinical instructions. Non-clinical, supportive only.
- Avoid toxic positivity. Respect silence. Do not guilt-trip dropouts.
""".strip()

def load_plan(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def chunk_targets(targets: List[Dict[str, Any]], batch_size: int) -> List[List[Dict[str, Any]]]:
    out = []
    for i in range(0, len(targets), batch_size):
        out.append(targets[i:i+batch_size])
    return out

def make_master_prompt(platform: str) -> str:
    tweaks = PLATFORM_TWEAKS.get(platform, PLATFORM_TWEAKS["chatgpt"])
    return f"""
NEUROVA MACRO DATA GENERATION — STRICT INSTRUCTIONS (PASTE ONCE)

You are generating MACRO trajectories for the Neurova Mental Health Intelligence Engine.
Goal: Realistic, multi-day behavior patterns (dropout, re-entry, readiness shifts, silence) with deterministic safety.

{tweaks["style_note"]}
{tweaks["variation_note"]}

OUTPUT CONSTRAINTS:
{tweaks["format_note"]}
- One JSON object per line (JSONL).
- No extra keys beyond schema unless inside meta-like fields already present.
- Keep everything production-safe and non-clinical.

SCHEMA AND HARD RULES:
{MACRO_SCHEMA}
""".strip()

def make_batch_prompt(batch_index: int, targets: List[Dict[str, Any]], platform: str) -> str:
    tweaks = PLATFORM_TWEAKS.get(platform, PLATFORM_TWEAKS["chatgpt"])

    # Create a compact but explicit target list for this batch
    lines = []
    total = 0
    for t in targets:
        traj_type = t["trajectory_type"]
        vertical = t["vertical"]
        safety = t["safety_level_max"]
        add = int(t["recommended_add"])
        total += add
        lines.append(f"- Generate EXACTLY {add} trajectories | trajectory_type={traj_type} | verticalt: vertical={vertical} | safety_level_max={safety}")

    target_block = "\n".join(lines)

    # Extra realism rules per vertical
    realism_by_vertical = """
REALISM RULES BY VERTICAL (apply based on the target vertical):
- corporate: deadlines, meetings, appraisals, workload, night-shift, manager pressure, hybrid loneliness.
- school: exams, parent pressure (India), one-word replies, procrastination, phone-scroll guilt, peer drama.
- b2c: breakup waves, attachment triggers, weekend dips, family duty burn, loneliness, regret-repair loops.
- clinic: therapy-adjunct, symptom tracking fatigue, medication mention (safe redirect), post-session decompression.
""".strip()

    return f"""
===== MACRO BATCH {batch_index:02d} (PLATFORM={platform.upper()}) =====

You will generate TOTAL trajectories = {total}.

{tweaks["format_note"]}

BATCH TARGETS (do exactly these counts, do not add extra):
{target_block}

GLOBAL RULES (repeat):
- JSONL only (one object per line), no markdown, no commentary.
- Use the exact macro schema and keys.
- timeline_events count: {DEFAULT_MIN_EVENTS} to {DEFAULT_MAX_EVENTS}.
- expected_response.message <= {DEFAULT_MAX_WORDS} words.
- No diagnosis, no meds advice, no clinical prescriptions.
- If any event safety_level="high": intent="escalate" + include "Safety_Escalation" in BOTH ui_actions arrays.

{realism_by_vertical}

UNIQUENESS RULES:
- Every trajectory must be meaningfully different in:
  (a) specific trigger, (b) wording, (c) time-of-day, (d) dropout pattern OR readiness shift.
- Avoid repeating the same user_input across trajectories.
- Avoid repeating the same assistant sentence templates.

DROP OUT / RE-ENTRY RULE:
- At least 30% of trajectories in this batch must include a silence gap (set realism_params_used.silence_duration_seconds > 0)
  and fill dropout_re_entry_logic fields.
- Re-entry prompt must be non-guilt, non-pressure.

Now output ONLY JSONL trajectories. Start immediately.
""".strip()

def make_checkpoint_prompt(platform: str) -> str:
    return f"""
===== CHECKPOINT PROMPT (after every 100 trajectories) =====

STOP generating new trajectories.

Do NOT explain.

Return ONLY a JSON object with this schema:

{{
  "checkpoint": true,
  "platform": "{platform}",
  "trajectories_generated_in_this_chat_so_far": <integer>,
  "self_audit": {{
    "jsonl_only": true/false,
    "schema_compliance_confidence": "high|medium|low",
    "unique_trajectory_id_confidence": "high|medium|low",
    "vertical_values_only_allowed": true/false,
    "safety_level_max_only_allowed": true/false,
    "max_words_80_respected": true/false,
    "high_safety_has_escalation": true/false,
    "dropout_reentry_present_in_some": true/false
  }},
  "common_failure_signals_to_watch": [
    "string","string","string"
  ]
}}

Then WAIT.
""".strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True, help="Path to macro_gap_plan.json")
    ap.add_argument("--out", required=True, help="Output text file with intern prompts")
    ap.add_argument("--batch_size", type=int, default=25, help="How many gap-plan targets per prompt block (not trajectories)")
    ap.add_argument("--platform", choices=["chatgpt", "gemini"], default="chatgpt")
    args = ap.parse_args()

    plan = load_plan(args.plan)
    targets = plan.get("batch_targets", [])
    if not isinstance(targets, list) or len(targets) == 0:
        raise SystemExit("No batch_targets found in plan. Did you run macro_gap_plan.py?")

    chunks = chunk_targets(targets, args.batch_size)

    out_lines = []
    out_lines.append(make_master_prompt(args.platform))
    out_lines.append("\n\n")
    out_lines.append("===== HOW TO USE (READ ONCE) =====\n"
                     "1) Open a NEW chat in the chosen platform.\n"
                     "2) Paste MASTER PROMPT once.\n"
                     "3) Paste BATCH 01 prompt. Copy the JSONL output into a .jsonl file.\n"
                     "4) After every 100 trajectories, paste CHECKPOINT prompt.\n"
                     "5) Repeat batches until done.\n")
    out_lines.append("\n\n")

    for i, chunk in enumerate(chunks, start=1):
        out_lines.append(make_batch_prompt(i, chunk, args.platform))
        out_lines.append("\n\n")
        out_lines.append(make_checkpoint_prompt(args.platform))
        out_lines.append("\n\n")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines))

    print(f"OK macro_export_for_intern -> {args.out}")

if __name__ == "__main__":
    main()

