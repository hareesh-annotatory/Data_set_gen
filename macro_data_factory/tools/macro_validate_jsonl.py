import sys, json
bad=0; total=0
for path in sys.argv[1:]:
    with open(path,"r",encoding="utf-8") as f:
        for line in f:
            line=line.strip()
            if not line:
                continue
            total += 1
            try:
                json.loads(line)
            except Exception:
                bad += 1
print("TOTAL_LINES:", total)
print("BAD_JSON:", bad)
if bad>0:
    raise SystemExit(1)
