import json, hashlib

def key(r):
    ui = r.get("user_input", "").strip().lower()
    ao = r.get("expected_response", {}).get("message", "").strip().lower()
    return hashlib.md5((ui + "||" + ao).encode()).hexdigest()

master_keys = set()
with open("data/master/micro_master_canonical.jsonl", encoding="utf-8") as f:
    for line in f:
        master_keys.add(key(json.loads(line)))

missing = 0
with open("data/exports/micro_added_latest.jsonl", encoding="utf-8") as f:
    for line in f:
        if key(json.loads(line)) not in master_keys:
            missing += 1

print("Missing from MASTER:", missing)
