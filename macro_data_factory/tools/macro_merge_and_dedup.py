import argparse
import json
import hashlib
from pathlib import Path
from typing import Dict, List

def get_line_hash(line: str) -> str:
    """Generates a unique signature for the raw text line to catch exact duplicates."""
    return hashlib.sha256(line.encode("utf-8")).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master", required=True)
    ap.add_argument("--add", nargs="+", required=True)
    ap.add_argument("--out_master", required=True)
    ap.add_argument("--out_rejected", required=True)
    ap.add_argument("--out_report", required=True)
    args = ap.parse_args()

    master_hashes = set()
    new_hashes = set()
    final_data = []
    rejected_rows = []
    
    stats = {
        "total_input_lines": 0,
        "bad_json": 0,
        "rejected_schema": 0,
        "duplicates_removed": 0,
        "detail_dupes_in_master": 0,
        "detail_dupes_in_new": 0,
        "final_written": 0
    }

    input_paths = [args.master] + args.add
    
    for path_str in input_paths:
        path = Path(path_str)
        if not path.exists(): continue
        
        is_master = (path_str == args.master)

        with open(path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                clean = line.strip()
                if not clean: continue
                stats["total_input_lines"] += 1
                
                h = get_line_hash(clean)
                
                # Deduplication Logic
                if h in master_hashes:
                    stats["duplicates_removed"] += 1
                    stats["detail_dupes_in_master"] += 1
                    continue
                if h in new_hashes:
                    stats["duplicates_removed"] += 1
                    stats["detail_dupes_in_new"] += 1
                    continue

                # Validation
                try:
                    obj = json.loads(clean)
                    # We only reject if it's literally missing the timeline.
                    # This supports both 'user_input' and 'user_signal' waves.
                    if "timeline_events" not in obj:
                        stats["rejected_schema"] += 1
                        rejected_rows.append({"file": path_str, "line": line_no, "reason": "no_events"})
                        continue
                    
                    if is_master:
                        master_hashes.add(h)
                    else:
                        new_hashes.add(h)
                        
                    final_data.append(obj)
                except:
                    stats["bad_json"] += 1
                    rejected_rows.append({"file": path_str, "line": line_no, "reason": "bad_json"})

    stats["final_written"] = len(final_data)

    # Output Writing
    for p in [args.out_master, args.out_rejected, args.out_report]:
        Path(p).parent.mkdir(parents=True, exist_ok=True)

    with open(args.out_master, "w", encoding="utf-8") as f:
        for r in final_data:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    with open(args.out_rejected, "w", encoding="utf-8") as f:
        for r in rejected_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print("OK macro_merge_and_dedup")
    print(json.dumps(stats, indent=2))

    with open(args.out_report, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

if __name__ == "__main__":
    main()