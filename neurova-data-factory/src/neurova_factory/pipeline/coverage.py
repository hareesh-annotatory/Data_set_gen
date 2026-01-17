import json, os
from collections import Counter


def compute_micro_coverage(rows):
    c = Counter(
        (r["vertical"], r["persona_mode"], r["safety_level"], r["intent"])
        for r in rows
    )
    return {"buckets": {"|".join(map(str, k)): v for k, v in c.items()}}


def load_json(path):
    with open(path, "r") as f:
        return json.load(f)


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)


def update_coverage_state(state_path, micro_cov, run_id):
    state = load_json(state_path)
    state["micro"] = micro_cov
    state["last_run_id"] = run_id
    save_json(state_path, state)
