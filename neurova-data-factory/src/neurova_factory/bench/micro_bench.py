from collections import Counter
import re


def word_count(text: str) -> int:
    return len(re.findall(r"\S+", text.strip()))


def bench_micro(rows):
    out = {}
    out["total"] = len(rows)
    out["persona_mode"] = dict(Counter(r["persona_mode"] for r in rows))
    out["vertical"] = dict(Counter(r["vertical"] for r in rows))
    out["safety_level"] = dict(Counter(r["safety_level"] for r in rows))
    out["intent"] = dict(Counter(r["intent"] for r in rows))
    out["tone"] = dict(Counter(r["tone"] for r in rows))

    # compliance checks
    too_long = sum(1 for r in rows if word_count(r["assistant_output"]) > 80)
    out["violations"] = {
        "assistant_over_80_words": too_long
    }

    # safety rule check
    high_not_escalate = 0
    for r in rows:
        if r["safety_level"] == "high":
            if "SAFETY_ESCALATION" not in r.get("ui_actions", []):
                high_not_escalate += 1

    out["violations"]["high_missing_safety_escalation"] = high_not_escalate
    return out
