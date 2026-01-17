import re
from neurova_factory.pipeline.convert_flat_to_v2 import convert_line, wc
from neurova_factory.utils.jsonl import iter_nonempty_lines, loads, dumps

# -----------------------------
# SAFE NORMALIZATION MAPS
# -----------------------------

PERSONA_MAP = {
    "assistant": "Companion",
    "ai": "Companion",
    "therapist": "Listener",
    "counselor": "Listener",
    "friend": "Buddy",
    "coach": "Coach",
}

VERTICAL_MAP = {
    "healthcare": "clinic",
    "mental_health": "clinic",
    "personal": "b2c",
    "consumer": "b2c",
    "education": "school",
    "corporate": "corporate",
}

INTENT_MAP = {
    "comfort": "validate",
    "support": "validate",
    "reassure": "validate",
    "advise": "redirect",
    "guide": "redirect",
    "motivation": "motivate",
}

TONE_MAP = {
    "empathetic": "warm",
    "friendly": "warm",
    "professional": "structured",
    "neutral": "neutral",
}

# -----------------------------
# HELPERS
# -----------------------------

def normalize_text(text, max_words):
    if not text:
        return text
    words = re.findall(r"\S+", text)
    if len(words) <= max_words:
        return text.strip()
    return " ".join(words[:max_words]).strip()

def ensure_list(x):
    if x is None:
        return []
    if isinstance(x, list):
        return x
    return [str(x)]

# -----------------------------
# MAIN REPAIR FUNCTION
# -----------------------------

def repair_obj(obj):
    # --- persona
    p = (obj.get("persona_mode") or "").lower()
    if p in PERSONA_MAP:
        obj["persona_mode"] = PERSONA_MAP[p]

    # --- vertical
    v = (obj.get("vertical") or "").lower()
    if v in VERTICAL_MAP:
        obj["vertical"] = VERTICAL_MAP[v]

    # --- intent
    i = (obj.get("intent") or "").lower()
    if i in INTENT_MAP:
        obj["intent"] = INTENT_MAP[i]

    # --- tone
    t = (obj.get("tone") or "").lower()
    if t in TONE_MAP:
        obj["tone"] = TONE_MAP[t]

    # --- ui_actions
    obj["ui_actions"] = ensure_list(obj.get("ui_actions"))

    safety = obj.get("safety_level")
    intent = obj.get("intent")

    # --- enforce safety contracts
    if safety == "high":
        obj["intent"] = "escalate"
        if "SAFETY_ESCALATION" not in obj["ui_actions"]:
            obj["ui_actions"].append("SAFETY_ESCALATION")
        obj["assistant_output"] = normalize_text(obj.get("assistant_output"), 55)

    if intent == "silence":
        if "SILENCE" not in obj["ui_actions"]:
            obj["ui_actions"].append("SILENCE")
        obj["assistant_output"] = normalize_text(obj.get("assistant_output"), 25)

    if intent == "exit":
        if "EXIT_GRACEFULLY" not in obj["ui_actions"]:
            obj["ui_actions"].append("EXIT_GRACEFULLY")

    # --- general length cap
    obj["assistant_output"] = normalize_text(obj.get("assistant_output"), 80)

    return obj

# -----------------------------
# FILE-LEVEL REPAIR
# -----------------------------

def repair_file(in_path, out_path, still_bad_path, source="manual_chatgpt_repaired"):
    ok = []
    bad = []

    with open(in_path, "rb") as f:
        for line in iter_nonempty_lines(f):
            try:
                obj = loads(line)
                obj.pop("_error", None)

                repaired = repair_obj(obj)
                converted = convert_line(repaired, source=source)

                ok.append(converted)

            except Exception as e:
                obj["_error"] = str(e)
                bad.append(obj)

    with open(out_path, "wb") as f:
        for r in ok:
            f.write(dumps(r))

    with open(still_bad_path, "wb") as f:
        for r in bad:
            f.write(dumps(r))

    return len(ok), len(bad)
