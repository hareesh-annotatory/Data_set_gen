import json
from collections import Counter, defaultdict
from fix_jsonl_neurova_v2 import (
    normalize_raw,
    extract_json_objects,
    looks_like_neurova_micro,
)

def signature(o):
    return (
        o.get("persona_mode",""),
        o.get("safety_level",""),
        str(o.get("user_context",{}).get("vertical","")),
        o.get("user_input","").strip(),
        o.get("expected_response",{}).get("intent",""),
    )

def main():
    # 1️⃣ Load and normalize raw file
    with open("data/raw/micro_raw.txt", "r", encoding="utf-8") as f:
        raw = normalize_raw(f.read())

    objs = extract_json_objects(raw)

    # 2️⃣ Schema gate
    passed = [o for o in objs if looks_like_neurova_micro(o)]

    sig_counts = Counter()
    kept = []
    dropped = []
    dropped_by_sig = defaultdict(list)

    # 3️⃣ Dedup logic (same as fix_jsonl_neurova_v2)
    for o in passed:
        sig = signature(o)
        sig_counts[sig] += 1
        if sig_counts[sig] == 1:
            kept.append(o)
        else:
            dropped.append(o)
            dropped_by_sig[sig].append(o)

    # 4️⃣ Summary
    print("=== SUMMARY ===")
    print("Total parsed:", len(objs))
    print("Schema-valid:", len(passed))
    print("Duplicate dropped:", len(dropped))

    # 5️⃣ Top duplicate signatures
    print("\n=== TOP DUPLICATE SIGNATURES ===")
    for sig, cnt in sig_counts.most_common(10):
        if cnt > 1:
            print(cnt, sig)

    # 6️⃣ Dropped IDs
    print("\n=== DROPPED RECORD IDS ===")
    for o in dropped:
        print(o.get("id"))

    print("\nTotal dropped IDs:", len(dropped))

    # 7️⃣ Grouped by signature (WHY they were dropped)
    print("\n=== DROPPED IDS BY SIGNATURE ===")
    for sig, records in dropped_by_sig.items():
        print(f"\n{len(records)}× {sig}")
        for r in records:
            print("  -", r.get("id"))

    # 8️⃣ Example dropped record
    if dropped:
        print("\n=== EXAMPLE DROPPED RECORD ===")
        print(json.dumps(dropped[0], indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
