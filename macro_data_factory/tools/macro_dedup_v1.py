import json, sys, hashlib

def sig(o):
    vertical = o.get("vertical", "")
    ttype = o.get("trajectory_type", "")
    inputs = " | ".join(
        ev.get("user_input", "").strip().lower()
        for ev in o.get("timeline_events", [])
    )
    base = f"{vertical}::{ttype}::{inputs}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()

seen = set()
total = 0
kept = 0

with open(sys.argv[1], "r", encoding="utf-8") as fin, \
     open(sys.argv[2], "w", encoding="utf-8") as fout:
    for line in fin:
        if not line.strip():
            continue
        total += 1
        o = json.loads(line)
        h = sig(o)
        if h in seen:
            continue
        seen.add(h)
        fout.write(json.dumps(o, ensure_ascii=False) + "\n")
        kept += 1

print("TOTAL:", total)
print("KEPT:", kept)
print("DROPPED:", total - kept)
