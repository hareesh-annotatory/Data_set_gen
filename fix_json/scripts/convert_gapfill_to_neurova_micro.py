# convert_gapfill_to_neurova_micro.py
# Usage:
# python convert_gapfill_to_neurova_micro.py input.jsonl output_neurova.jsonl

import sys, json

def infer_mood(intent: str) -> str:
    """Best-effort mood inference (can be refined later)."""
    if intent in {"silence", "exit"}:
        return "withdrawn"
    if intent in {"escalate"}:
        return "distressed"
    if intent in {"validate", "reflect"}:
        return "low"
    return "medium"

def convert(obj: dict) -> dict:
    intent = obj.get("intent", "")
    tone = obj.get("tone", "")
    vertical = obj.get("vertical", "")

    return {
        # ---- REQUIRED CANONICAL FIELDS ----
        "sample_type": "chat",
        "persona_mode": obj["persona_mode"],
        "safety_level": obj["safety_level"],

        "user_context": {
            "vertical": vertical,
            "mood": infer_mood(intent),
        },

        "user_input": obj["user_input"],

        "expected_response": {
            "message": obj["assistant_output"],
            "ui_actions": obj.get("ui_actions", []),
            "intent": intent,
            "tone": tone,
        },

        # ---- PRESERVE EVERYTHING ELSE (NO DATA LOSS) ----
        "meta": {
            "sample_id": obj.get("sample_id"),
            "scenario_id": obj.get("scenario_id"),
            "language_style": obj.get("language_style"),
            "constraints_check": obj.get("constraints_check"),
            "tags": obj.get("tags"),
            "notes": obj.get("notes"),
        }
    }

def main():
    if len(sys.argv) != 3:
        print("Usage: python convert_gapfill_to_neurova_micro.py input.jsonl output.jsonl")
        sys.exit(1)

    inp, outp = sys.argv[1], sys.argv[2]

    with open(inp, "r", encoding="utf-8") as fin, \
         open(outp, "w", encoding="utf-8") as fout:

        n = 0
        for line in fin:
            if not line.strip():
                continue
            raw = json.loads(line)
            canon = convert(raw)
            fout.write(json.dumps(canon, ensure_ascii=False) + "\n")
            n += 1

    print(f"Converted {n} records → Neurova micro JSONL")

if __name__ == "__main__":
    main()
