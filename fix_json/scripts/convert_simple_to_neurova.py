import json, sys, uuid

def convert(obj):
    return {
        "id": obj.get("sample_id", str(uuid.uuid4())),
        "sample_type": "chat",
        "persona_mode": obj["persona_mode"],

        "user_context": {
            "vertical": obj.get("vertical"),
            "mood": 2   # default / inferred
        },

        "user_input": obj["user_input"],

        "expected_response": {
            "message": obj.get("assistant_output", ""),
            "intent": obj.get("intent"),
            "tone": obj.get("tone"),
            "ui_actions": [
                {"type": a, "payload": {}}
                for a in obj.get("ui_actions", [])
            ]
        },

        "safety_level": obj.get("safety_level", "low")
    }

def main(inp, outp):
    with open(inp, "r", encoding="utf-8") as fin, \
         open(outp, "w", encoding="utf-8") as fout:
        for line in fin:
            if not line.strip():
                continue
            raw = json.loads(line)
            fout.write(json.dumps(convert(raw), ensure_ascii=False) + "\n")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
