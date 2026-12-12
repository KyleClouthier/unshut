"""Unshut PLAIN libraries (open format, Dec 2026): for libraries anyone builds on their own computer.
Layout: [vectors: n x d float16, row-major][text: zstd blocks of records][footer JSON][8-byte footer length].
Each text record is "title | section | source | licence | date" + newline + passage text, the same header as the big
compressed libraries, so every result carries where it came from. Search is exact (every vector is scored), which is
fast up to about a million passages. Big compressed libraries (all of Wikipedia) use the compressed format (reader.py)."""
from __future__ import annotations
import json, struct
import numpy as np, zstandard as zstd

MAGIC = 'unshut-plain-1'
BLOCK = 64 * 1024


def is_plain(path: str) -> bool:
    try:
        with open(path, 'rb') as f:
            f.seek(-8, 2); fl = struct.unpack('<Q', f.read(8))[0]; f.seek(-8 - fl, 2)
            return json.loads(f.read(fl)).get('format') == MAGIC
    except Exception:
        return False


def write(path: str, vectors: np.ndarray, records: list[str], manifest: dict) -> dict:
    """vectors: n x d, unit length; records: n strings (header line, newline, text)."""
    n, d = vectors.shape
    assert n == len(records) and n > 0
    cz = zstd.ZstdCompressor(level=12)
    with open(path, 'wb') as f:
        v = vectors.astype(np.float16, copy=False).tobytes(); f.write(v); text_off = len(v)
        blocks, cur, pos = [], [], []                     # pos[i] = (block, offset in block, length)
        size = 0
        for r in records:
            b = r.encode('utf-8')
            if size + len(b) > BLOCK and cur:
                blocks.append(b''.join(cur)); cur, size = [], 0
            pos.append((len(blocks), size, len(b))); cur.append(b); size += len(b)
        blocks.append(b''.join(cur))
        offs = [0]
        for blk in blocks:
            z = cz.compress(blk); f.write(z); offs.append(offs[-1] + len(z))
        meta = {'format': MAGIC, 'n': n, 'd': d, 'text_off': text_off, 'block_offs': offs,
                'pos': [list(p) for p in pos], 'manifest': manifest}
        j = json.dumps(meta, separators=(',', ':')).encode('utf-8'); f.write(j); f.write(struct.pack('<Q', len(j)))
    return {'passages': n, 'dims': d, 'bytes': text_off + offs[-1] + len(j) + 8}


class PlainPack:
    def __init__(self, path: str):
        self.f = open(path, 'rb'); self.f.seek(-8, 2); fl = struct.unpack('<Q', self.f.read(8))[0]; self.f.seek(-8 - fl, 2)
        self.m = json.loads(self.f.read(fl)); self.manifest = self.m.get('manifest', {})
        self.manifest.setdefault('passages', self.m['n'])
        self.V = np.memmap(path, np.float16, 'r', 0, (self.m['n'], self.m['d']))
        self.dz = zstd.ZstdDecompressor(); self.cache = {}

    def _record(self, i: int) -> str:
        b, o, ln = self.m['pos'][i]
        if b not in self.cache:
            a, z = self.m['block_offs'][b], self.m['block_offs'][b + 1]
            self.f.seek(self.m['text_off'] + a); self.cache[b] = self.dz.decompress(self.f.read(z - a), max_output_size=1 << 24)
        return self.cache[b][o:o + ln].decode('utf-8', 'replace')

    def search(self, qvec, question: str = '', topk: int = 5, **_):
        q = qvec.astype(np.float32); n = self.m['n']; best_s, best_i = [], []
        for a in range(0, n, 262144):                     # chunked so memory stays small on big files
            s = np.asarray(self.V[a:a + 262144], np.float32) @ q
            k = min(topk * 4, len(s)); top = np.argpartition(-s, k - 1)[:k]
            best_s.append(s[top]); best_i.append(top + a)
        s = np.concatenate(best_s); i = np.concatenate(best_i); order = np.argsort(-s)[:topk]
        out = []
        for k in order:
            head, _, body = self._record(int(i[k])).partition('\n')
            out.append((int(i[k]), float(s[k]), head, body.strip()))
        return out
