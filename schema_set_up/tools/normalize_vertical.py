import json, sys

ALLOWED = {"b2c", "school", "corporate", "clinic"}

def fix(v):
    if not v or v not in ALLOWED:
        return "b2c"
    return v

total = 0

with open(sys.argv[1], "r", encoding="utf-8") as fin, \
     open(sys.argv[2], "w", encoding="utf-8") as fout:
    for line in fin:
        total += 1
        obj = json.loads(line)
        ctx = obj.setdefault("user_context", {})
        v = ctx.get("vertical")
        ctx["vertical"] = fix(v)
        fout.write(json.dumps(obj, ensure_ascii=False) + "\n")

print("VERTICAL NORMALIZATION COMPLETE")
print("TOTAL LINES:", total)
