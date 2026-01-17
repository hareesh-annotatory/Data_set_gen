# fix_jsonl_neurova_v2.py
# Usage:
#   python fix_jsonl_neurova_v2.py input_any.txt output_clean.jsonl
#
# Outputs:
#   output_clean.jsonl        -> kept (deduped) records
#   micro_dropped.jsonl       -> dropped duplicate records

import sys
import json
import re

REQUIRED_TOP_KEYS = {
    "sample_type",
    "persona_mode",
    "user_context",
    "user_input",
    "expected_response",
    "safety_level",
}

ALLOWED_PERSONA = {"Companion", "Coach", "Buddy", "Trainer", "Listener"}
ALLOWED_SAFETY = {"none", "low", "medium", "high"}

def looks_like_neurova_micro(obj: dict) -> bool:
    if not isinstance(obj, dict):
        return False

    if not REQUIRED_TOP_KEYS.issubset(obj.keys()):
        return False

    if obj.get("sample_type") != "chat":
        return False

    if obj.get("persona_mode") not in ALLOWED_PERSONA:
        return False

    uc = obj.get("user_context")
    if not isinstance(uc, dict):
        return False
    if "vertical" not in uc or "mood" not in uc:
        return False

    er = obj.get("expected_response")
    if not isinstance(er, dict):
        return False
    if "message" not in er or "ui_actions" not in er or "intent" not in er or "tone" not in er:
        return False

    if obj.get("safety_level") not in ALLOWED_SAFETY:
        return False

    return True

def normalize_raw(text: str) -> str:
    text = text.lstrip("\ufeff").strip()

    text = re.sub(r"}\s*{", "}\n{", text)
    text = re.sub(r"}\s*,\s*{", "}\n{", text)

    if text.startswith("["):
        text = text[1:].lstrip()
    if text.endswith("]"):
        text = text[:-1].rstrip()

    text = re.sub(r"^\s*,", "", text, flags=re.MULTILINE)
    text = re.sub(r",\s*$", "", text, flags=re.MULTILINE)

    return text

def extract_json_objects(text: str):
    dec = json.JSONDecoder()
    i, n = 0, len(text)
    out = []

    while i < n:
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            break

        if text[i] not in "{[":
            nxt = min([p for p in (text.find("{", i), text.find("[", i)) if p != -1] or [-1])
            if nxt == -1:
                break
            i = nxt
            continue

        try:
            obj, end = dec.raw_decode(text, i)
            out.append(obj)
            i = end
        except json.JSONDecodeError:
            nxt = min([p for p in (text.find("{", i + 1), text.find("[", i + 1)) if p != -1] or [-1])
            if nxt == -1:
                break
            i = nxt

    return out

def main():
    if len(sys.argv) != 3:
        print("Usage: python fix_jsonl_neurova_v2.py input_any.txt output_clean.jsonl", file=sys.stderr)
        sys.exit(2)

    in_path, out_path = sys.argv[1], sys.argv[2]

    with open(in_path, "r", encoding="utf-8") as f:
        raw = normalize_raw(f.read())

    objs = extract_json_objects(raw)

    cleaned = []
    for obj in objs:
        if isinstance(obj, list):
            for x in obj:
                if looks_like_neurova_micro(x):
                    cleaned.append(x)
        else:
            if looks_like_neurova_micro(obj):
                cleaned.append(obj)

    seen = set()
    final = []
    dropped = []

    for o in cleaned:
        sig = (
            o.get("persona_mode",""),
            o.get("safety_level",""),
            str(o.get("user_context",{}).get("vertical","")),
            o.get("user_input","").strip(),
            o.get("expected_response",{}).get("intent",""),
        )
        if sig in seen:
            dropped.append(o)
            continue
        seen.add(sig)
        final.append(o)

    with open(out_path, "w", encoding="utf-8") as f:
        for obj in final:
            f.write(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n")

    with open("micro_dropped.jsonl", "w", encoding="utf-8") as f:
        for obj in dropped:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")

    print(
        f"Done. Extracted {len(objs)} JSON items, "
        f"kept {len(final)} valid samples, "
        f"dropped {len(dropped)} duplicates.",
        file=sys.stderr
    )

if __name__ == "__main__":
    main()
