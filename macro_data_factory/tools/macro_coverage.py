import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Any, Iterable, Tuple, List

ALLOWED_VERTICALS = {"b2c", "corporate", "school", "clinic"}
ALLOWED_SAFETY = {"none", "low", "medium", "high"}

def iter_jsonl(path: str) -> Iterable[Dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        for ln, line in enumerate(f, start=1):
            s = line.strip()
            if not s:
                continue
            try:
                obj = json.loads(s)
                if not isinstance(obj, dict):
                    raise ValueError("Line JSON is not an object")
                yield obj
            except Exception as e:
                yield {"__bad_json__": True, "__line__": ln, "__error__": str(e), "__raw__": s[:500]}

def get_field(obj: Dict[str, Any], key: str):
    return obj.get(key, None)

def norm_str(x):
    if x is None:
        return None
    if isinstance(x, str):
        return x.strip()
    return str(x).strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="infile", required=True, help="Input macro JSONL")
    ap.add_argument("--out", dest="outfile", required=True, help="Output JSON report")
    ap.add_argument("--low_threshold", type=int, default=10, help="Low-count threshold for gap reporting")
    args = ap.parse_args()

    infile = args.infile
    outfile = args.outfile
    low_thr = args.low_threshold

    total_lines = 0
    bad_json = 0

    # Primary counts
    by_type = Counter()
    by_vertical = Counter()
    by_safety = Counter()

    # Grids
    type_vertical = Counter()  # (type, vertical)
    type_safety = Counter()    # (type, safety)
    type_vertical_safety = Counter()  # (type, vertical, safety)

    # Unknowns / schema problems
    invalid_vertical = Counter()
    invalid_safety = Counter()
    missing_fields = Counter()

    for obj in iter_jsonl(infile):
        if obj.get("__bad_json__"):
            bad_json += 1
            continue

        total_lines += 1

        ttype = norm_str(get_field(obj, "trajectory_type"))
        vertical = norm_str(get_field(obj, "vertical"))
        safety = norm_str(get_field(obj, "safety_level_max"))

        if not ttype:
            missing_fields["trajectory_type"] += 1
            ttype = "UNKNOWN_TRAJECTORY_TYPE"
        if not vertical:
            missing_fields["vertical"] += 1
            vertical = "None"
        if not safety:
            missing_fields["safety_level_max"] += 1
            safety = "None"

        # record raw distributions (even if invalid) so you see what's happening
        by_type[ttype] += 1
        by_vertical[vertical] += 1
        by_safety[safety] += 1

        # validate enums
        if vertical not in ALLOWED_VERTICALS:
            invalid_vertical[vertical] += 1
        if safety not in ALLOWED_SAFETY:
            invalid_safety[safety] += 1

        # grids (use whatever values exist)
        type_vertical[(ttype, vertical)] += 1
        type_safety[(ttype, safety)] += 1
        type_vertical_safety[(ttype, vertical, safety)] += 1

    # Build gap lists only for allowed vertical/safety cells
    all_types = sorted([t for t in by_type.keys() if t and t != "UNKNOWN_TRAJECTORY_TYPE"])
    allowed_types = all_types[:]  # we assume all types seen are allowed types

    zero_cells: List[Dict[str, Any]] = []
    low_cells: List[Dict[str, Any]] = []

    for t in allowed_types:
        for v in sorted(ALLOWED_VERTICALS):
            c = type_vertical.get((t, v), 0)
            if c == 0:
                zero_cells.append({"trajectory_type": t, "vertical": v, "count": 0})
            elif c < low_thr:
                low_cells.append({"trajectory_type": t, "vertical": v, "count": c})

    zero_cells_safety: List[Dict[str, Any]] = []
    low_cells_safety: List[Dict[str, Any]] = []

    for t in allowed_types:
        for s in sorted(ALLOWED_SAFETY):
            c = type_safety.get((t, s), 0)
            if c == 0:
                zero_cells_safety.append({"trajectory_type": t, "safety_level_max": s, "count": 0})
            elif c < low_thr:
                low_cells_safety.append({"trajectory_type": t, "safety_level_max": s, "count": c})

    # Recommend targets: prioritize zeros, then low counts (by vertical first)
    recommended_targets = []
    for item in zero_cells[:]:
        recommended_targets.append({
            "trajectory_type": item["trajectory_type"],
            "vertical": item["vertical"],
            "recommended_add": max(low_thr, 10),
            "reason": "zero_count_type_vertical"
        })
    # Add low cells next
    for item in sorted(low_cells, key=lambda x: x["count"]):
        recommended_targets.append({
            "trajectory_type": item["trajectory_type"],
            "vertical": item["vertical"],
            "recommended_add": max(low_thr - item["count"], 5),
            "reason": "low_count_type_vertical"
        })

    out = {
        "file": infile,
        "total_lines_parsed": total_lines,
        "bad_json_lines": bad_json,
        "allowed_verticals": sorted(ALLOWED_VERTICALS),
        "allowed_safety_levels": sorted(ALLOWED_SAFETY),
        "missing_fields": dict(missing_fields),
        "invalid_vertical_values": dict(invalid_vertical),
        "invalid_safety_values": dict(invalid_safety),
        "counts": {
            "trajectory_type": by_type.most_common(),
            "vertical": by_vertical.most_common(),
            "safety_level_max": by_safety.most_common(),
        },
        "coverage": {
            "type_x_vertical": [
                {"trajectory_type": t, "vertical": v, "count": c}
                for (t, v), c in type_vertical.most_common()
            ],
            "type_x_safety": [
                {"trajectory_type": t, "safety_level_max": s, "count": c}
                for (t, s), c in type_safety.most_common()
            ],
            # this can get large; keep it but it's needed for precision
            "type_x_vertical_x_safety": [
                {"trajectory_type": t, "vertical": v, "safety_level_max": s, "count": c}
                for (t, v, s), c in type_vertical_safety.most_common()
            ],
        },
        "gaps": {
            "low_threshold": low_thr,
            "zero_cells_type_x_vertical": zero_cells,
            "low_cells_type_x_vertical": low_cells,
            "zero_cells_type_x_safety": zero_cells_safety,
            "low_cells_type_x_safety": low_cells_safety,
        },
        "recommended_gap_targets": recommended_targets[:300],  # cap list
    }

    Path(outfile).parent.mkdir(parents=True, exist_ok=True)
    with open(outfile, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"OK macro_coverage: total_lines={total_lines} bad_json={bad_json} -> {outfile}")

if __name__ == "__main__":
    main()

