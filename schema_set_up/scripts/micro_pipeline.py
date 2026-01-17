import json
import argparse
import random
from pathlib import Path

def stable_signature(x):
    return (
        x.get("persona_mode"),
        x.get("user_context", {}).get("vertical"),
        x.get("user_input"),
        x.get("expected_response", {}).get("intent"),
        x.get("expected_response", {}).get("message"),
    )

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--eval_ratio", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    Path(args.outdir).mkdir(parents=True, exist_ok=True)

    seen = set()
    canonical = []
    bad_json = 0

    with open(args.input, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                bad_json += 1
                continue

            sig = stable_signature(obj)
            if sig in seen:
                continue
            seen.add(sig)
            canonical.append(obj)

    canon_path = Path(args.outdir) / "micro_canonical_dedup.jsonl"
    with open(canon_path, "w", encoding="utf-8") as f:
        for x in canonical:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")

    random.seed(args.seed)
    random.shuffle(canonical)

    n_eval = int(len(canonical) * args.eval_ratio)
    eval_set = canonical[:n_eval]
    train_set = canonical[n_eval:]

    train_path = Path(args.outdir) / "micro_train.jsonl"
    eval_path = Path(args.outdir) / "micro_eval.jsonl"

    with open(train_path, "w", encoding="utf-8") as f:
        for x in train_set:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")

    with open(eval_path, "w", encoding="utf-8") as f:
        for x in eval_set:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")

    print("PIPELINE COMPLETE")
    print("canonical_dedup:", len(canonical))
    print("train:", len(train_set))
    print("eval:", len(eval_set))
    print("bad_json:", bad_json)

if __name__ == "__main__":
    main()
