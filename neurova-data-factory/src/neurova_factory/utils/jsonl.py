import orjson

def loads(line: bytes):
    return orjson.loads(line)

def dumps(obj) -> bytes:
    return orjson.dumps(obj) + b"\n"

def iter_nonempty_lines(byte_iter):
    for line in byte_iter:
        if line and line.strip():
            yield line
