import os, hashlib
from neurova_factory.utils.jsonl import iter_nonempty_lines, loads, dumps

def norm_key(r):
    ui = (r.get("user_input","").strip().lower())
    ao = (r.get("expected_response",{}).get("message","").strip().lower())
    return hashlib.md5((ui + "||" + ao).encode()).hexdigest()

def merge(master_path, new_path, out_master_path, out_added_path):
    master_keys = set()
    master_rows = []

    with open(master_path, "rb") as f:
        for line in iter_nonempty_lines(f):
            r = loads(line)
            master_rows.append(r)
            master_keys.add(norm_key(r))

    added = []
    with open(new_path, "rb") as f:
        for line in iter_nonempty_lines(f):
            r = loads(line)
            k = norm_key(r)
            if k not in master_keys:
                master_keys.add(k)
                master_rows.append(r)
                added.append(r)

    os.makedirs(os.path.dirname(out_master_path), exist_ok=True)
    with open(out_master_path, "wb") as f:
        for r in master_rows:
            f.write(dumps(r))

    os.makedirs(os.path.dirname(out_added_path), exist_ok=True)
    with open(out_added_path, "wb") as f:
        for r in added:
            f.write(dumps(r))

    return len(master_rows), len(added)
