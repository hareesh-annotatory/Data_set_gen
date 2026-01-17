# tools/macro_stats.py
import argparse
import json
from collections import Counter
from typing import Any, List

def safe_str(x: Any) -> str:
    if x is None:
        return "None"
    if isinstance(x, str):
        x = x.strip()
        return x if x else "None"
    return str(x)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="infile", required=True, help="Input macro JSONL file")
    ap.add_argument("--top_n", type=int, default=15, help="Top N trajectory types to print")
    args = ap.parse_args()

    total = 0
    bad_json = 0

    vertical_c = Counter()
    safety_c = Counter()
    type_c = Counter()

    events_counts: List[int] = []

    with open(args.infile, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            total += 1
            try:
                obj = json.loads(line)
            except Exception:
                bad_json += 1
                continue

            v = safe_str(obj.get("vertical")).lower()
            smax = safe_str(obj.get("safety_level_max")).lower()
            t = safe_str(obj.get("trajectory_type"))

            vertical_c[v] += 1
            safety_c[smax] += 1
            type_c[t] += 1

            ev = obj.get("timeline_events")
            if isinstance(ev, list):
                events_counts.append(len(ev))

    print(f"FILE: {args.infile}")
    print(f"TOTAL_LINES: {total}")
    print(f"BAD_JSON: {bad_json}")
    print()

    print("VERTICAL:")
    for k, v in vertical_c.most_common():
        print(f"  {k} : {v}")
    print()

    print("SAFETY_LEVEL_MAX:")
    for k, v in safety_c.most_common():
        print(f"  {k} : {v}")
    print()

    print("TOP_TRAJECTORY_TYPES:")
    for k, v in type_c.most_common(args.top_n):
        print(f"  {k} : {v}")
    print()

    if events_counts:
        mn = min(events_counts)
        mx = max(events_counts)
        avg = sum(events_counts) / len(events_counts)
        print("TIMELINE_EVENTS_COUNT_STATS:")
        print(f"  trajectories_with_events: {len(events_counts)}")
        print(f"  min_events: {mn}")
        print(f"  max_events: {mx}")
        print(f"  avg_events: {avg:.2f}")
    else:
        print("TIMELINE_EVENTS_COUNT_STATS:")
        print("  trajectories_with_events: 0")
        print("  min_events: 0")
        print("  max_events: 0")
        print("  avg_events: 0.00")

if __name__ == "__main__":
    main()
