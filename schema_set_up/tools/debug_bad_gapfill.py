import json
import re
from pathlib import Path

input_file = "data/inbox/Chatgptgapfill.jsonl"
clean_output = "data/inbox/Chatgptgapfill_CLEANED.jsonl"
broken_output = "data/inbox/Chatgptgapfill_BROKEN.jsonl"

stats = {"total": 0, "recovered": 0, "empty": 0, "broken": 0}

def attempt_repair(line):
    # 1. Try to find the JSON object if there is extra text around it
    match = re.search(r'(\{.*\})', line)
    if match:
        return match.group(1)
    return line

with open(input_file, "r", encoding="utf-8") as f_in, \
     open(clean_output, "w", encoding="utf-8") as f_clean, \
     open(broken_output, "w", encoding="utf-8") as f_broken:

    for i, line in enumerate(f_in, 1):
        stats["total"] += 1
        clean_line = line.strip()
        
        if not clean_line:
            stats["empty"] += 1
            continue
            
        try:
            # Try standard load
            json_obj = json.loads(clean_line)
        except:
            try:
                # Attempt Repair: extract JSON from noise
                repaired = attempt_repair(clean_line)
                json_obj = json.loads(repaired)
            except Exception as e:
                stats["broken"] += 1
                error_report = {"line_no": i, "error": str(e), "content": clean_line}
                f_broken.write(json.dumps(error_report, ensure_ascii=False) + "\n")
                continue

        # If we reach here, the JSON is valid (or repaired)
        f_clean.write(json.dumps(json_obj, ensure_ascii=False) + "\n")
        stats["recovered"] += 1

print(f"DONE. Recovered {stats['recovered']} lines. {stats['broken']} lines were too broken to fix.")