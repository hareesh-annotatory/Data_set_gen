import json
import argparse
import random

parser = argparse.ArgumentParser()
parser.add_argument("--in", dest="inp", required=True)
parser.add_argument("--train", required=True)
parser.add_argument("--eval", required=True)
parser.add_argument("--eval_ratio", type=float, default=0.2)
parser.add_argument("--seed", type=int, default=42)

args = parser.parse_args()

random.seed(args.seed)

rows = []
with open(args.inp, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if line:
            rows.append(line)

total = len(rows)
eval_size = int(total * args.eval_ratio)

random.shuffle(rows)

eval_rows = rows[:eval_size]
train_rows = rows[eval_size:]

with open(args.train, "w", encoding="utf-8") as f:
    for r in train_rows:
        f.write(r + "\n")

with open(args.eval, "w", encoding="utf-8") as f:
    for r in eval_rows:
        f.write(r + "\n")

print("SPLIT COMPLETE")
print("Total:", total)
print("Train:", len(train_rows))
print("Eval:", len(eval_rows))
