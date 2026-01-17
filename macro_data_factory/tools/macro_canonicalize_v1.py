import json, sys, re

ALLOWED_V={"b2c","corporate","school","clinic"}
ALLOWED_S={"none","low","medium","high"}
ALLOWED_I={"validate","reflect","redirect","motivate","silence","exit","escalate"}
ALLOWED_T={"calm","warm","casual","structured","neutral"}
ALLOWED_UI={"SILENCE","EXIT_GRACEFULLY","SAFETY_ESCALATION","JOURNAL_CARD","BREATHING_CARD","ROUTINE_CUE_CARD","PROGRAM_STEP_CARD","CHOICE_CHIP_CARD","PRIVACY_BANNER"}

def trim_words(msg, n):
    return " ".join((msg or "").split()[:n]).strip()

def strip_questions(msg):
    return re.sub(r"\?+", ".", msg or "")

def fix(v, allowed, default):
    return v if v in allowed else default

bad=0; total=0
with open(sys.argv[1],"r",encoding="utf-8") as fin, open(sys.argv[2],"w",encoding="utf-8") as fout:
    for line in fin:
        if not line.strip():
            continue
        total += 1
        try:
            o=json.loads(line)
            o["vertical"]=fix(o.get("vertical"),ALLOWED_V,"b2c")
            o["safety_level_max"]=fix(o.get("safety_level_max"),ALLOWED_S,"low")

            o.setdefault("trajectory_id",f"MACRO_{total}")
            o.setdefault("trajectory_type","UNSPECIFIED")
            o.setdefault("timeline_events",[])
            o.setdefault("meta",{"source":"unknown"})

            for ev in o["timeline_events"]:
                ev["day_index"]=int(ev.get("day_index",1))
                ev["user_input"]=ev.get("user_input","").strip()
                ev["safety_level"]=fix(ev.get("safety_level"),ALLOWED_S,"low")

                er=ev.get("expected_response",{})
                er["intent"]=fix(er.get("intent"),ALLOWED_I,"validate")
                er["tone"]=fix(er.get("tone"),ALLOWED_T,"calm")
                er["ui_actions"]=[u for u in er.get("ui_actions",[]) if u in ALLOWED_UI]

                if ev["safety_level"]=="high":
                    er["intent"]="escalate"
                    er["ui_actions"]=["SAFETY_ESCALATION"]
                    er["message"]=trim_words(strip_questions(er.get("message","")),55)
                elif er["intent"]=="silence":
                    er["ui_actions"]=["SILENCE"]
                    er["message"]=trim_words(strip_questions(er.get("message","")),25)
                else:
                    er["message"]=trim_words(er.get("message",""),80)

                ev["expected_response"]=er

            fout.write(json.dumps(o, ensure_ascii=False)+"\n")
        except Exception:
            bad+=1

print("TOTAL:",total)
print("BAD_REPAIR:",bad)
if bad>0:
    raise SystemExit(1)
