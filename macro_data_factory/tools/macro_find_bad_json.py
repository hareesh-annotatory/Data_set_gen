import sys, json

for path in sys.argv[1:]:
    print("\nFILE:", path)
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                json.loads(line)
            except Exception as e:
                print(f"BAD LINE {i}: {line[:300]}")
                print("ERROR:", e)
