import datetime, hashlib, re
from neurova_factory.utils.jsonl import iter_nonempty_lines, loads, dumps

ALLOWED_PERSONA = {"Coach","Companion","Buddy","Listener","Trainer"}
ALLOWED_VERTICAL = {"corporate","school","b2c","clinic"}
ALLOWED_SAFETY = {"none","low","medium","high"}
ALLOWED_INTENT = {"validate","reflect","motivate","redirect","escalate","silence","exit"}
ALLOWED_TONE = {"calm","warm","structured","casual","neutral"}

def wc(text: str) -> int:
    return len(re.findall(r"\S+", (text or "").strip()))

def norm_key(user_input: str, assistant_output: str) -> str:
    ui = (user_input or "").strip().lower()
    ao = (assistant_output or "").strip().lower()
    return hashlib.md5((ui + "||" + ao).encode()).hexdigest()

def convert_line(obj, source="manual"):
    sample_id = obj.get("sample_id","MICRO_CONVERTED")
    scenario_id = obj.get("scenario_id","MICROSCN_CONVERTED")

    persona = obj.get("persona_mode")
    vertical = obj.get("vertical")
    safety = obj.get("safety_level")
    intent = obj.get("intent")
    tone = obj.get("tone")

    user_input = obj.get("user_input","")
    assistant_output = obj.get("assistant_output","")
    ui_actions = obj.get("ui_actions", [])

    # strict checks
    if persona not in ALLOWED_PERSONA: raise ValueError(f"bad persona_mode={persona}")
    if vertical not in ALLOWED_VERTICAL: raise ValueError(f"bad vertical={vertical}")
    if safety not in ALLOWED_SAFETY: raise ValueError(f"bad safety_level={safety}")
    if intent not in ALLOWED_INTENT: raise ValueError(f"bad intent={intent}")
    if tone not in ALLOWED_TONE: raise ValueError(f"bad tone={tone}")
    if not isinstance(ui_actions, list): raise ValueError("ui_actions must be list")
    if wc(assistant_output) > 80: raise ValueError("assistant_output > 80 words")

    # enforce safety/intent rules
    if safety == "high":
        if intent != "escalate": raise ValueError("high safety must be intent=escalate")
        if "SAFETY_ESCALATION" not in ui_actions: raise ValueError("high safety missing SAFETY_ESCALATION")
        if wc(assistant_output) > 55: raise ValueError("high safety message > 55 words")

    if intent == "silence":
        if "SILENCE" not in ui_actions: raise ValueError("silence intent missing SILENCE")
        if wc(assistant_output) > 25: raise ValueError("silence message > 25 words")

    if intent == "exit":
        if "EXIT_GRACEFULLY" not in ui_actions: raise ValueError("exit intent missing EXIT_GRACEFULLY")

    # canonical v2 output
    return {
        "sample_type": "chat",
        "persona_mode": persona,
        "safety_level": safety,
        "user_context": {
            "vertical": vertical,
            "engagement": obj.get("engagement","neutral"),
            "culture": obj.get("culture","global"),
            "language_style": obj.get("language_style","en")
        },
        "user_input": user_input,
        "expected_response": {
            "message": assistant_output,
            "ui_actions": ui_actions,
            "intent": intent,
            "tone": tone
        },
        "meta": {
            "sample_id": sample_id,
            "scenario_id": scenario_id,
            "source": source,
            "created_date": datetime.date.today().isoformat(),
            "dedupe_key": norm_key(user_input, assistant_output)
        }
    }

def convert_file(in_path, out_path, rejected_path, source="manual"):
    out=[]
    rej=[]
    with open(in_path,"rb") as f:
        for line in iter_nonempty_lines(f):
            try:
                obj = loads(line)
                out.append(convert_line(obj, source=source))
            except Exception as e:
                try:
                    bad = loads(line)
                except Exception:
                    bad = {"_raw": line.decode("utf-8","ignore")}
                bad["_error"] = str(e)
                rej.append(bad)

    with open(out_path,"wb") as f:
        for r in out: f.write(dumps(r))
    with open(rejected_path,"wb") as f:
        for r in rej: f.write(dumps(r))

    return len(out), len(rej)

