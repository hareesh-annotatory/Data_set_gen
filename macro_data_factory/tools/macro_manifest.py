import sys, json, hashlib

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

run_id = sys.argv[1]
master_path = sys.argv[2]
out_path = sys.argv[3]

manifest = {
    "run_id": run_id,
    "master_path": master_path,
    "master_lines": sum(1 for _ in open(master_path, "r", encoding="utf-8")),
    "master_sha256": sha256(master_path)
}

with open(out_path, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

print("MANIFEST_WRITTEN:", out_path)
