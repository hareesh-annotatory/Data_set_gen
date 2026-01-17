import json

count = 0
with open("data/master/micro_master_canonical.jsonl", encoding="utf-8") as f:
    for _ in f:
        count += 1

print("MASTER lines:", count)
