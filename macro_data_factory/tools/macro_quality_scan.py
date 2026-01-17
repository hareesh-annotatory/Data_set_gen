import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Dict, Any, Iterable, List, Tuple

ALLOWED_PERSONAS = {"Listener", "Buddy", "Companion", "Coach", "Trainer"}
ALLOWED_VERTICALS = {"b2c", "corporate", "school", "clinic"}
ALLOWED_SAFETY = {"none", "low", "medium", "high"}
ALLOWED_INTENTS = {"validate", "reflect", "redirect", "motivate", "silence", "exit", "escalate"}
ALLOWED_TONES = {"calm", "warm", "casual", "structured", "neutral"}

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

def word_count(text: str) -> int:
    if not text:
        return 0
    return len([w for w in text.strip().split() if w])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="infile", required=True)
    ap.add_argument("--out", dest="outfile", required=True)
    ap.add_argument("--silence_threshold", type=int, default=3600)
    ap.add_argument("--min_events", type=int, default=6)
    ap.add_argument("--max_events", type=int, default=12)
    ap.add_argument("--max_words", type=int, default=80)
    args = ap.parse_args()

    infile = args.infile
    outfile = args.outfile

    total = 0
    bad_json = 0

    # Quality metrics counters
    has_memory_ge2 = 0
    has_adapt_ge1 = 0
    has_silence_gap = 0
    has_dropout_reentry = 0

    # Coverage stats
    persona_counts = Counter()
    vertical_counts = Counter()
    safety_counts = Counter()
    type_counts = Counter()

    # Violations and missing fields
    missing_fields = Counter()
    enum_violations = Counter()
    event_count_violations: List[Dict[str, Any]] = []
    word_limit_violations: List[Dict[str, Any]] = []
    expected_response_shape_violations: List[Dict[str, Any]] = []
    timeline_shape_violations: List[Dict[str, Any]] = []

    # More: detect repetitive broken schema in events
    bad_event_records = 0

    for obj in iter_jsonl(infile):
        if obj.get("__bad_json__"):
            bad_json += 1
            continue

        total += 1

        tid = norm_str(obj.get("trajectory_id")) or f"NO_ID_{total}"
        vertical = norm_str(obj.get("vertical"))
        ttype = norm_str(obj.get("trajectory_type")) or "UNKNOWN_TRAJECTORY_TYPE"
        safety_max = norm_str(obj.get("safety_level_max"))

        type_counts[ttype] += 1
        vertical_counts[vertical] += 1
        safety_counts[safety_max] += 1

        # validate basic enums (record but do not stop)
        if vertical not in ALLOWED_VERTICALS:
            enum_violations[f"vertical:{vertical}"] += 1
        if safety_max not in ALLOWED_SAFETY:
            enum_violations[f"safety_level_max:{safety_max}"] += 1

        # personas
        user_profile = obj.get("user_profile") or {}
        prefs = user_profile.get("persona_mode_preferences")
        if not isinstance(prefs, list) or len(prefs) == 0:
            missing_fields["user_profile.persona_mode_preferences"] += 1
        else:
            for p in prefs:
                ps = norm_str(p)
                persona_counts[ps] += 1
                if ps not in ALLOWED_PERSONAS:
                    enum_violations[f"persona:{ps}"] += 1

        # timeline events
        events = obj.get("timeline_events")
        if not isinstance(events, list):
            missing_fields["timeline_events"] += 1
            timeline_shape_violations.append({"trajectory_id": tid, "reason": "timeline_events_not_list"})
            continue

        ev_n = len(events)
        if ev_n < args.min_events or ev_n > args.max_events:
            event_count_violations.append({"trajectory_id": tid, "count": ev_n, "min": args.min_events, "max": args.max_events})

        # memory/adaptation
        mem = obj.get("memory_state_updates")
        if isinstance(mem, list) and len(mem) >= 2:
            has_memory_ge2 += 1
        else:
            # treat missing or too short as missing for quality
            missing_fields["memory_state_updates<2"] += 1

        adapt = obj.get("adaptation_rules_triggered")
        if isinstance(adapt, list) and len(adapt) >= 1:
            has_adapt_ge1 += 1
        else:
            missing_fields["adaptation_rules_triggered<1"] += 1

        # dropout/re-entry
        dr = obj.get("dropout_re_entry_logic") or {}
        dropout_day = dr.get("dropout_day", None)
        re_entry_day = dr.get("re_entry_day", None)
        if dropout_day is not None and re_entry_day is not None:
            has_dropout_reentry += 1

        # silence gap check + validate event schema and word limits
        found_silence = False
        for i, ev in enumerate(events):
            if not isinstance(ev, dict):
                bad_event_records += 1
                continue

            rp = ev.get("realism_params_used") or {}
            silence_sec = rp.get("silence_duration_seconds", 0)
            try:
                if isinstance(silence_sec, str):
                    silence_sec = int(silence_sec.strip())
                elif silence_sec is None:
                    silence_sec = 0
            except Exception:
                silence_sec = 0

            if silence_sec >= args.silence_threshold:
                found_silence = True

            # expected_response checks
            er = ev.get("expected_response")
            if not isinstance(er, dict):
                expected_response_shape_violations.append({
                    "trajectory_id": tid, "event_index": i, "reason": "expected_response_not_object"
                })
                continue

            msg = er.get("message", "")
            wc = word_count(msg)
            if wc > args.max_words:
                word_limit_violations.append({
                    "trajectory_id": tid, "event_index": i, "word_count": wc, "max_words": args.max_words
                })

            intent = norm_str(er.get("intent"))
            tone = norm_str(er.get("tone"))
            ui_actions = er.get("ui_actions")

            if intent not in ALLOWED_INTENTS:
                enum_violations[f"intent:{intent}"] += 1
            if tone not in ALLOWED_TONES:
                enum_violations[f"tone:{tone}"] += 1
            if not isinstance(ui_actions, list):
                enum_violations["ui_actions:not_list"] += 1

        if found_silence:
            has_silence_gap += 1

    def pct(x: int, denom: int) -> float:
        if denom <= 0:
            return 0.0
        return round((x * 100.0) / denom, 2)

    out = {
        "file": infile,
        "total_trajectories": total,
        "bad_json_lines": bad_json,
        "distribution": {
            "vertical": vertical_counts.most_common(),
            "safety_level_max": safety_counts.most_common(),
            "trajectory_type_top": type_counts.most_common(30),
            "persona_mode_preferences_counts": persona_counts.most_common(),
        },
        "quality_metrics": {
            "memory_state_updates_ge2": {"count": has_memory_ge2, "pct": pct(has_memory_ge2, total)},
            "adaptation_rules_ge1": {"count": has_adapt_ge1, "pct": pct(has_adapt_ge1, total)},
            "has_silence_gap_ge_threshold": {"count": has_silence_gap, "pct": pct(has_silence_gap, total), "threshold_seconds": args.silence_threshold},
            "has_dropout_and_reentry": {"count": has_dropout_reentry, "pct": pct(has_dropout_reentry, total)},
        },
        "violations": {
            "missing_fields_summary": dict(missing_fields),
            "enum_violations_summary": dict(enum_violations),
            "event_count_violations_count": len(event_count_violations),
            "event_count_violations_sample": event_count_violations[:50],
            "word_limit_violations_count": len(word_limit_violations),
            "word_limit_violations_sample": word_limit_violations[:50],
            "expected_response_shape_violations_count": len(expected_response_shape_violations),
            "expected_response_shape_violations_sample": expected_response_shape_violations[:50],
            "timeline_shape_violations_count": len(timeline_shape_violations),
            "timeline_shape_violations_sample": timeline_shape_violations[:50],
            "bad_event_records_count": bad_event_records,
        },
        "recommended_actions": [
            "If word_limit_violations_count > 0: regenerate those trajectory types with stricter <=80 word instruction.",
            "If memory_state_updates<2 is high: enforce generation rule to always include 2+ memory updates.",
            "If adaptation_rules_triggered<1 is high: enforce rule_name + new_tone changes each trajectory.",
            "If dropout coverage is low: create a dedicated batch focusing on dropout_day/re_entry_day with non-guilt prompts."
        ]
    }

    Path(outfile).parent.mkdir(parents=True, exist_ok=True)
    with open(outfile, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"OK macro_quality_scan: total={total} bad_json={bad_json} -> {outfile}")

if __name__ == "__main__":
    main()

