import orjson, os
from neurova_factory.utils.jsonl import loads, iter_nonempty_lines
from neurova_factory.bench.micro_bench import bench_micro


def load_rows(path):
    rows = []
    with open(path, "rb") as f:
        for line in iter_nonempty_lines(f):
            rows.append(loads(line))
    return rows


def run(path, out_path):
    rows = load_rows(path)
    rep = bench_micro(rows)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(orjson.dumps(rep, option=orjson.OPT_INDENT_2))
    return rep
