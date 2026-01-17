import sys, random

random.seed(42)

inp = sys.argv[1]
out_train = sys.argv[2]
out_eval = sys.argv[3]

with open(inp, "r", encoding="utf-8") as f:
    lines = [l for l in f if l.strip()]

random.shuffle(lines)

cut = int(len(lines) * 0.8)

with open(out_train, "w", encoding="utf-8") as f:
    f.writelines(lines[:cut])

with open(out_eval, "w", encoding="utf-8") as f:
    f.writelines(lines[cut:])

print("TOTAL:", len(lines))
print("TRAIN:", cut)
print("EVAL:", len(lines) - cut)
