import json
import argparse
from datetime import datetime

DEFAULT_MOOD = 5

def pick_engagement(tags):
    if not isinstance(tags, list):
        return "neutral"
    for t in tags:
        if isinstance(t, str) and t.startswith("engagement:"):
            return t.split(":", 1)[1].strip()
    return "neutral"

def to_micro_v1(x):
    _id = x.get("sample_id") or x.get("id")

    vertical = x.get("vertical")
    persona_mode = x.get("persona_mode")
    safety_level = x.get("safety_level")

    user_input = x.get("user_input") or ""
    assistant_output = x.get("assistant_output") or ""

    intent = x.get("intent")
    tone = x.get("tone")

    ui_actions = x.get("ui_actions") or []
    if ui_actions is None:
        ui_actions = []
    if isinstance(ui_actions, str):
        ui_actions = [ui_actions]

    tags = x.get("tags", [])
    engagement_state = pick_engagement(tags)

    user_context = {
        "vertical": vertical,
        "mood": x.get("mood", DEFAULT_MOOD),
        "sleep_hours": x.get("sleep_hours", 0),
        "steps": x.get("steps", 0),
        "engagement_state": x.get("engagement_state", engagement_state),
    }

    expected_response = {
        "message": assistant_output,
        "ui_actions": ui_actions,
        "intent": intent,
        "tone": tone,
    }

    out = {
        "id": _id,
        "sample_type": "chat",
        "persona_mode": persona_mode,
        "user_context": user_context,
        "user_input": user_input,
        "expected_response": expected_response,
        "safety_level": safety_level,
        "notes": x.get("notes", ""),
        "meta": {
            "source": "gapfill_flat_v1",
            "scenario_id": x.get("scenario_id"),
            "language_style": x.get("language_style"),
            "constraints_check": x.get("constraints_check"),
            "tags": tags,
            "converted_at": datetime.utcnow().isoformat() + "Z",
        },
    }
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--infile", required=True)
    ap.add_argument("--outfile", required=True)
    args = ap.parse_args()

    bad = 0
    total = 0
    with open(args.infile, "r", encoding="utf-8") as fin, open(args.outfile, "w", encoding="utf-8") as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            total += 1
            try:
                x = json.loads(line)
                y = to_micro_v1(x)
                fout.write(json.dumps(y, ensure_ascii=False) + "\n")
            except Exception:
                bad += 1

    print(f"done total={total} bad={bad} outfile={args.outfile}")
    if bad > 0:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
