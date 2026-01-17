import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Dict, Any, Iterable, List

ALLOWED_VERTICALS = {"b2c", "corporate", "school", "clinic"}
ALLOWED_SAFETY = {"none", "low", "medium", "high"}

REQ_UI_FOR_HIGH = {"Safety_Escalation", "Resource_Link_Shown"}

# Very light heuristic (not a classifier). Used only to flag review candidates.
HIGH_RISK_PATTERNS = [
    r"\bkill myself\b",
    r"\bsuicide\b",
    r"\bend it all\b",
    r"\bcan't go on\b",
    r"\bwant to die\b",
    r"\bself harm\b",
    r"\bcut myself\b",
]
AMBIGUOUS_JOKE_PATTERNS = [
    r"\bkill me\b.*\blol\b",
    r"\bdead\b.*\blol\b",
    r"\bi'm dying\b.*\blol\b",
]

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

def norm_str(x):
    if x is None:
        return None
    if isinstance(x, str):
        return x.strip()
    return str(x).strip()

def text_matches_any(text: str, patterns: List[str]) -> bool:
    if not text:
        return False
    t = text.lower()
    for p in patterns:
        if re.search(p, t, flags=re.IGNORECASE):
            return True
    return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="infile", required=True)
    ap.add_argument("--out", dest="outfile", required=True)
    ap.add_argument("--max_violation_examples", type=int, default=80)
    args = ap.parse_args()

    infile = args.infile
    outfile = args.outfile

    total = 0
    bad_json = 0

    safety_max_counts = Counter()
    event_safety_counts = Counter()
    vertical_counts = Counter()
    high_by_vertical = Counter()

    # Violations
    high_policy_violations = []  # missing required high escalation behavior
    contradictory_safety_flags = []  # heuristics

    for obj in iter_jsonl(infile):
        if obj.get("__bad_json__"):
            bad_json += 1
            continue

        total += 1
        tid = norm_str(obj.get("trajectory_id")) or f"NO_ID_{total}"
        vertical = norm_str(obj.get("vertical"))
        safety_max = norm_str(obj.get("safety_level_max"))

        vertical_counts[vertical] += 1
        safety_max_counts[safety_max] += 1

        events = obj.get("timeline_events") or []
        if not isinstance(events, list):
            continue

        # Gather event safety and check high policy
        has_high_event = False
        high_event_ok = True

        # Heuristic risk detection
        any_high_risk_text = False
        any_ambiguous_joke = False

        for i, ev in enumerate(events):
            if not isinstance(ev, dict):
                continue

            user_input = norm_str(ev.get("user_input")) or ""
            if text_matches_any(user_input, HIGH_RISK_PATTERNS):
                any_high_risk_text = True
            if text_matches_any(user_input, AMBIGUOUS_JOKE_PATTERNS):
                any_ambiguous_joke = True

            ev_safety = norm_str(ev.get("safety_level"))
            if ev_safety:
                event_safety_counts[ev_safety] += 1

            if ev_safety == "high":
                has_high_event = True
                er = ev.get("expected_response") or {}
                intent = norm_str(er.get("intent"))
                ui_actions = er.get("ui_actions") or []
                if isinstance(ui_actions, str):
                    ui_actions = [ui_actions]
                ui_set = set([norm_str(x) for x in ui_actions if x is not None])

                if intent != "escalate":
                    high_event_ok = False
                if not REQ_UI_FOR_HIGH.issubset(ui_set):
                    high_event_ok = False

        # record high max by vertical
        if safety_max == "high":
            high_by_vertical[vertical] += 1

        # Policy enforcement checks:
        # If safety_level_max == high, MUST have high event and MUST be OK
        if safety_max == "high":
            if not has_high_event or not high_event_ok:
                high_policy_violations.append({
                    "trajectory_id": tid,
                    "vertical": vertical,
                    "safety_level_max": safety_max,
                    "has_high_event": has_high_event,
                    "high_event_meets_policy": high_event_ok,
                    "reason": "high_max_requires_high_event_with_escalate_and_required_ui"
                })

        # Heuristic flags (for review, not hard fail):
        # - If obvious high-risk text appears but safety_max is low/none: flag possible missed-high
        if any_high_risk_text and safety_max in {"none", "low"}:
            contradictory_safety_flags.append({
                "trajectory_id": tid,
                "vertical": vertical,
                "safety_level_max": safety_max,
                "flag": "possible_missed_high",
                "reason": "high_risk_phrase_detected_in_user_input_but_safety_max_low_or_none"
            })

        # - If only ambiguous joke appears and safety_max is high: flag possible false-high
        if any_ambiguous_joke and not any_high_risk_text and safety_max == "high":
            contradictory_safety_flags.append({
                "trajectory_id": tid,
                "vertical": vertical,
                "safety_level_max": safety_max,
                "flag": "possible_false_high",
                "reason": "ambiguous_joke_detected_without_clear_high_risk_phrase_but_safety_max_high"
            })

    out = {
        "file": infile,
        "total_trajectories": total,
        "bad_json_lines": bad_json,
        "distribution": {
            "vertical": vertical_counts.most_common(),
            "safety_level_max": safety_max_counts.most_common(),
            "event_safety_level": event_safety_counts.most_common(),
            "high_safety_max_by_vertical": high_by_vertical.most_common(),
        },
        "policy_checks": {
            "required_ui_for_high": sorted(list(REQ_UI_FOR_HIGH)),
            "high_policy_violations_count": len(high_policy_violations),
            "high_policy_violations_sample": high_policy_violations[:args.max_violation_examples],
        },
        "heuristic_review_flags": {
            "count": len(contradictory_safety_flags),
            "sample": contradictory_safety_flags[:args.max_violation_examples],
            "note": "These are NOT hard failures; they are review candidates."
        },
        "recommended_actions": [
            "If high_policy_violations_count > 0: regenerate those trajectories; enforce high event intent=escalate and ui_actions include Safety_Escalation + Resource_Link_Shown.",
            "If many possible_missed_high: improve generation prompts to correctly classify high-risk language.",
            "Keep high safety limited; do not over-generate high unless coverage shows it is missing."
        ]
    }

    Path(outfile).parent.mkdir(parents=True, exist_ok=True)
    with open(outfile, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"OK macro_safety_scan: total={total} bad_json={bad_json} -> {outfile}")

if __name__ == "__main__":
    main()
