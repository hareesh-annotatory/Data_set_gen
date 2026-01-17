import json

n = 0
with open("neurova_micro_valid.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        json.loads(line)
        n += 1

print("VALID LINES:", n)
