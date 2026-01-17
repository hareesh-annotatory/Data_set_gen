import json, sys

bad = 0
total = 0

with open(sys.argv[1], "r", encoding="utf-8") as fin, \
     open(sys.argv[2], "w", encoding="utf-8") as fout:
    for line in fin:
        total += 1
        try:
            o = json.loads(line)

            expected = {
                "intent": o.pop("intent", ""),
                "tone": o.pop("tone", ""),
                "message": o.pop("assistant_output", ""),
                "ui_actions": o.pop("ui_actions", [])
            }

            o["expected_response"] = expected
            fout.write(json.dumps(o, ensure_ascii=False) + "\n")
        except Exception:
            bad += 1

print(f"LIFT DONE | total={total} bad={bad}")
