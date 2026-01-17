import json


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def compute_gaps(coverage_state_path, targets_path, out_path):
    state = load_json(coverage_state_path)
    targets = load_json(targets_path)

    buckets = state.get("micro", {}).get("buckets", {})
    min_bucket = targets.get("min_per_bucket", 50)

    gaps = []
    for k, v in buckets.items():
        if v < min_bucket:
            gaps.append({
                "bucket": k,
                "count": v,
                "need": min_bucket - v
            })

    gaps = sorted(gaps, key=lambda x: x["need"], reverse=True)[:50]

    with open(out_path, "w") as f:
        json.dump({"top_gaps": gaps}, f, indent=2)
