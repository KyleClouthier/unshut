"""Build your own Unshut library from a folder of files: `unshut build <folder> <out.pack> [--name "My library"]`.
Reads .txt, .md and .pdf (PDF needs `pip install pypdf`), splits them into passages of about 900 characters at paragraph
breaks, understands each passage with the same small open model the app uses (on your own computer, nothing is sent
anywhere), and writes a plain Unshut library you can search with `unshut search`, the MCP server, or the app."""
from __future__ import annotations
import os, re, time
from pathlib import Path
import numpy as np
from . import plain
from .library import QuestionReader

DEFAULT_MODEL = 'Snowflake/snowflake-arctic-embed-xs'


def read_file(p: Path) -> str:
    if p.suffix.lower() == '.pdf':
        from pypdf import PdfReader
        return '\n\n'.join((pg.extract_text() or '') for pg in PdfReader(str(p)).pages)
    return p.read_text(encoding='utf-8', errors='replace')


def split(text: str, size: int = 900) -> list[str]:
    paras = [re.sub(r'\s+', ' ', x).strip() for x in re.split(r'\n\s*\n', text)]
    out, cur = [], ''
    for para in filter(None, paras):
        while len(para) > size * 1.5:                    # very long paragraph: cut at a sentence end near the size
            cut = para.rfind('. ', 0, size) + 1 or size
            out.append(para[:cut].strip()); para = para[cut:].strip()
        if cur and len(cur) + len(para) > size: out.append(cur); cur = para
        else: cur = (cur + ' ' + para).strip()
    if cur: out.append(cur)
    return out


def build(folder: str, out: str, name: str | None = None, source: str = 'Own files', licence: str = 'see source',
          model_dir: str | None = None, log=print) -> dict:
    t0 = time.time(); files = sorted(p for p in Path(folder).rglob('*') if p.suffix.lower() in ('.txt', '.md', '.pdf'))
    if not files: raise SystemExit(f'no .txt, .md or .pdf files in {folder}')
    reader = QuestionReader(DEFAULT_MODEL, model_dir); recs, texts = [], []
    date = time.strftime('%Y-%m-%d')
    for p in files:
        parts = split(read_file(p)); title = p.stem.replace('_', ' ').replace('-', ' ')
        for k, t in enumerate(parts):
            head = f'{title} | part {k + 1} | {source}: {p.name} | {licence} | {date}'
            recs.append(head + '\n' + t); texts.append(f'{title}\n{t}')
        log(f'  {p.name}: {len(parts)} passages')
    V = np.zeros((len(texts), reader.dim), np.float32)
    for a in range(0, len(texts), 64):
        V[a:a + 64] = reader.embed_docs(texts[a:a + 64])
        if a and a % 6400 == 0: log(f'  understood {a:,} of {len(texts):,} passages')
    info = plain.write(out, V, recs, {'name': name or Path(folder).name, 'built': date, 'model': DEFAULT_MODEL,
                                      'passages': len(recs), 'files': len(files)})
    log(f'wrote {out}: {info["passages"]:,} passages from {len(files)} files, {info["bytes"] / 2**20:.1f} MiB, {time.time() - t0:.0f} s')
    return info
