import os, time, random, shutil
from collections import Counter
import orjson

from neurova_factory.storage.factory import get_storage
from neurova_factory.utils.jsonl import loads, dumps, iter_nonempty_lines
from neurova_factory.schemas.micro_v1 import MicroSample
from neurova_factory.config import DEFAULT_TRAIN_SPLIT, DEFAULT_SEED


def _now_run_id(prefix="run"):
    return f"{prefix}_{time.strftime('%Y%m%d_%H%M%S')}"


def validate_micro(obj):
    # strict schema validation
    return MicroSample(**obj).model_dump()


def run_micro_pipeline(raw_prefix: str, runs_dir: str, run_id: str | None = None):
    storage = get_storage()
    run_id = run_id or _now_run_id("micro")

    out_base = os.path.join(runs_dir, run_id)
    os.makedirs(out_base, exist_ok=True)

    raw_files = storage.list_jsonl(raw_prefix)

    valid = []
    rejected = []
    bad_json = 0

    for fpath in raw_files:
        for line in iter_nonempty_lines(storage.read_jsonl_bytes(fpath)):
            try:
                obj = loads(line)
            except Exception:
                bad_json += 1
                rejected.append({
                    "_error": "bad_json",
                    "_source": fpath,
                    "_raw": line.decode("utf-8", "ignore"),
                })
                continue

            try:
                v = validate_micro(obj)
                v["_meta"] = {"source_file": fpath}
                valid.append(v)
            except Exception as e:
                obj["_error"] = str(e)
                obj["_source"] = fpath
                rejected.append(obj)

    # -----------------------------
    # EXACT DEDUPLICATION
    # -----------------------------
    seen = set()
    deduped = []
    for s in valid:
        key = (
            s["user_input"].strip().lower()
            + "||"
            + s["assistant_output"].strip().lower()
        )
        if key not in seen:
            seen.add(key)
            deduped.append(s)

    # -----------------------------
    # TRAIN / EVAL SPLIT (DETERMINISTIC)
    # -----------------------------
    random.seed(DEFAULT_SEED)
    random.shuffle(deduped)
    split = int(len(deduped) * DEFAULT_TRAIN_SPLIT)
    train = deduped[:split]
    eval_ = deduped[split:]

    canonical_dir = os.path.join(out_base, "canonical")
    rejected_dir = os.path.join(out_base, "rejected")
    os.makedirs(canonical_dir, exist_ok=True)
    os.makedirs(rejected_dir, exist_ok=True)

    def write_jsonl(path, rows):
        with open(path, "wb") as f:
            for r in rows:
                f.write(dumps(r))

    write_jsonl(os.path.join(canonical_dir, "micro_canonical_dedup.jsonl"), deduped)
    write_jsonl(os.path.join(canonical_dir, "micro_train.jsonl"), train)
    write_jsonl(os.path.join(canonical_dir, "micro_eval.jsonl"), eval_)
    write_jsonl(os.path.join(rejected_dir, "micro_rejected.jsonl"), rejected)

    # -----------------------------
    # REPORTING (STRINGIFY ENUM KEYS)
    # -----------------------------
    def dist_str(rows, key):
        return dict(Counter(str(r[key]) for r in rows))

    report = {
        "run_id": run_id,
        "raw_files": raw_files,
        "counts": {
            "valid_pre_dedupe": len(valid),
            "canonical_dedup": len(deduped),
            "train": len(train),
            "eval": len(eval_),
            "rejected": len(rejected),
            "bad_json": bad_json,
        },
        "dists": {
            "persona_mode": dist_str(deduped, "persona_mode"),
            "vertical": dist_str(deduped, "vertical"),
            "safety_level": dist_str(deduped, "safety_level"),
            "intent": dist_str(deduped, "intent"),
            "tone": dist_str(deduped, "tone"),
        },
    }

    with open(os.path.join(out_base, "manifest_micro.json"), "wb") as f:
        f.write(orjson.dumps(report, option=orjson.OPT_INDENT_2))

    # -----------------------------
    # LATEST POINTERS (STABLE PATHS)
    # -----------------------------
    latest_dir = os.path.join("data", "canonical", "micro")
    os.makedirs(latest_dir, exist_ok=True)

    shutil.copyfile(
        os.path.join(canonical_dir, "micro_canonical_dedup.jsonl"),
        os.path.join(latest_dir, "micro_canonical_dedup.jsonl"),
    )
    shutil.copyfile(
        os.path.join(canonical_dir, "micro_train.jsonl"),
        os.path.join(latest_dir, "micro_train.jsonl"),
    )
    shutil.copyfile(
        os.path.join(canonical_dir, "micro_eval.jsonl"),
        os.path.join(latest_dir, "micro_eval.jsonl"),
    )

    return report
