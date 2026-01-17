import json
from collections import Counter

INPUT = "./out/micro_canonical_dedup.jsonl"
# INPUT = "../data/master/micro_master_canonical.jsonl"

total = 0
bad_json = 0

persona_counts = Counter()
vertical_counts = Counter()
safety_counts = Counter()

with open(INPUT, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            bad_json += 1
            continue

        total += 1

        persona = obj.get("persona_mode", "UNKNOWN")
        safety = obj.get("safety_level", "UNKNOWN")
        vertical = obj.get("user_context", {}).get("vertical", "UNKNOWN")

        persona_counts[persona] += 1
        safety_counts[safety] += 1
        vertical_counts[vertical] += 1

print("\n=== FINAL DATASET STATS ===")
print("Total lines:", total)
print("Bad JSON:", bad_json)

print("\nPersona distribution:")
for k, v in persona_counts.items():
    print(f"  {k}: {v}")

print("\nVertical distribution:")
for k, v in vertical_counts.items():
    print(f"  {k}: {v}")

print("\nSafety distribution:")
for k, v in safety_counts.items():
    print(f"  {k}: {v}")
