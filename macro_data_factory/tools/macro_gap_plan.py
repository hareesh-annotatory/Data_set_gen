# tools/macro_gap_plan.py
import argparse
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple

ALLOWED_VERTICALS = {"b2c", "corporate", "school", "clinic"}
ALLOWED_SAFETY = {"none", "low", "medium", "high"}

def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coverage", required=True, help="Path to macro_coverage.json")
    ap.add_argument("--out", required=True, help="Output plan json file")
    ap.add_argument("--target_per_cell", type=int, default=20, help="Target count per (type, vertical, safety) cell")
    ap.add_argument("--min_add", type=int, default=5, help="Minimum add for a low cell")
    ap.add_argument("--max_batch", type=int, default=400, help="Max planned items in this batch")
    ap.add_argument("--cap_high_pct", type=float, default=0.08, help="Max fraction of batch allowed as HIGH safety")
    ap.add_argument("--cap_medium_pct", type=float, default=0.35, help="Max fraction of batch allowed as MEDIUM safety")
    args = ap.parse_args()

    cov = load_json(args.coverage)

    target = args.target_per_cell
    min_add = args.min_add
    max_batch = args.max_batch
    cap_high_pct = args.cap_high_pct
    cap_medium_pct = args.cap_medium_pct

    # Extract observed grid counts from coverage
    grid = cov.get("coverage", {}).get("type_x_vertical_x_safety", [])
    # Build dict: (type, vertical, safety) -> count
    counts = {}
    types_seen = set()
    for item in grid:
        t = item.get("trajectory_type")
        v = item.get("vertical")
        s = item.get("safety_level_max")
        c = int(item.get("count", 0))
        if not t:
            continue
        types_seen.add(t)
        counts[(t, v, s)] = c

    # If coverage contains invalid vertical/safety, we ignore those in planning.
    def get_count(t: str, v: str, s: str) -> int:
        return counts.get((t, v, s), 0)

    # Build candidate targets for all seen types × allowed vertical × allowed safety
    candidates: List[Dict[str, Any]] = []
    for t in sorted(types_seen):
        # Skip placeholder types
        if t in {"UNKNOWN_TRAJECTORY_TYPE", None, ""}:
            continue
        for v in sorted(ALLOWED_VERTICALS):
            for s in sorted(ALLOWED_SAFETY):
                c = get_count(t, v, s)
                if c < target:
                    add = max(target - c, min_add)
                    candidates.append({
                        "trajectory_type": t,
                        "vertical": v,
                        "safety_level_max": s,
                        "current_count": c,
                        "target_count": target,
                        "recommended_add": add,
                        "priority": 0 if c == 0 else 1,
                        "reason": "zero_cell" if c == 0 else "low_cell"
                    })

    # Sort: zeros first, then lowest count, then (type, vertical, safety)
    candidates.sort(key=lambda x: (x["priority"], x["current_count"], x["trajectory_type"], x["vertical"], x["safety_level_max"]))

    planned: List[Dict[str, Any]] = []
    total_planned = 0

    # Safety caps for batch planning
    planned_high = 0
    planned_medium = 0

    def would_break_caps(safety: str, add: int, total_after: int) -> bool:
        nonlocal planned_high, planned_medium
        if total_after <= 0:
            return False
        high_after = planned_high + (add if safety == "high" else 0)
        med_after = planned_medium + (add if safety == "medium" else 0)
        if high_after / total_after > cap_high_pct:
            return True
        if med_after / total_after > cap_medium_pct:
            return True
        return False

    for item in candidates:
        if total_planned >= max_batch:
            break

        add = item["recommended_add"]
        safety = item["safety_level_max"]

        # Never plan too many from one cell at once (prevents overfitting & duplicate spirals)
        add = min(add, 25)

        # Do not exceed max_batch
        add = min(add, max_batch - total_planned)

        # Enforce caps by shrinking add if needed
        while add > 0 and would_break_caps(safety, add, total_planned + add):
            add -= 1

        if add <= 0:
            continue

        out_item = dict(item)
        out_item["recommended_add"] = add
        planned.append(out_item)

        total_planned += add
        if safety == "high":
            planned_high += add
        if safety == "medium":
            planned_medium += add

    # Produce a compact summary for humans
    summary = {
        "batch_target_total": total_planned,
        "max_batch": max_batch,
        "target_per_cell": target,
        "caps": {
            "cap_high_pct": cap_high_pct,
            "cap_medium_pct": cap_medium_pct
        },
        "planned_counts_by_safety": {
            "high": planned_high,
            "medium": planned_medium,
            "low_or_none": total_planned - planned_high - planned_medium
        },
        "note": "This plan is generated from macro_coverage.json. Execute in batches; after generation, re-run coverage/quality/safety scans and regenerate plan."
    }

    plan = {
        "source_coverage_file": cov.get("file"),
        "coverage_total_lines_parsed": cov.get("total_lines_parsed"),
        "batch_plan_summary": summary,
        "batch_targets": planned
    }

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    print(f"OK macro_gap_plan: planned={total_planned} -> {args.out}")

if __name__ == "__main__":
    main()
