"""Official Unshut libraries (openly licensed, hosted free on Hugging Face) and where this computer keeps them.
`unshut setup <name>` downloads one (resumable) and makes it the default library; nothing else is sent anywhere."""
from __future__ import annotations
import json, os
from pathlib import Path

REPO = 'Rapscallion123/unshut-libraries'
CATALOG = {
    'starter': dict(file='emergency-starter.pack', size=4_300_000,
                    about='Emergency library: first aid, safe water, storms, fire and more (4 MB). For a one-minute try.'),
    'wikipedia': dict(file='wikipedia-en-nano-2026-08-v2b.pack', size=9_690_503_941,
                      about='All of English Wikipedia, August 2026, phone edition: 32.5M passages, first aid kept whole (9.7 GB).'),
    'complete': dict(file='wikipedia-en-nano-2026-08-complete.pack', size=19_436_923_646,
                     about='All of English Wikipedia, August 2026, every passage in full (19.4 GB).'),
}

def home() -> Path:
    """~/.unshut (or $UNSHUT_HOME): libraries, settings and the savings record live here."""
    h = Path(os.environ.get('UNSHUT_HOME') or Path.home() / '.unshut'); h.mkdir(parents=True, exist_ok=True); return h

def load_config() -> dict:
    p = home() / 'config.json'
    try: return json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError): return {}

def save_config(cfg: dict) -> None:
    p = home() / 'config.json'; tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(cfg, indent=1), encoding='utf-8'); os.replace(tmp, p)
    try: os.chmod(p, 0o600)            # may hold a search key: owner only
    except OSError: pass

def default_library() -> str | None:
    """The library to search when none is given: $UNSHUT_LIBRARY, else the one `unshut setup` chose."""
    p = os.environ.get('UNSHUT_LIBRARY') or load_config().get('library')
    return p if p and os.path.exists(p) else None

def setup(name: str = 'starter', make_default: bool = True) -> str:
    """Download an official library (resumes if interrupted) and return its path."""
    if name not in CATALOG: raise SystemExit(f"Unknown library '{name}'. Choose one of: {', '.join(CATALOG)}")
    from huggingface_hub import hf_hub_download
    c = CATALOG[name]; folder = home() / 'libraries'; folder.mkdir(exist_ok=True)
    done = folder / c['file']
    if not done.exists():
        import shutil
        free = shutil.disk_usage(folder).free; need = int(c['size'] * 1.05) + 300_000_000   # + the question reader
        if free < need:
            raise SystemExit(f"Not enough disk space for '{name}': needs about {need / 1e9:.1f} GB, {free / 1e9:.1f} GB free in {folder}. "
                             "Free some space, set UNSHUT_HOME to a bigger drive, or try: unshut setup wikipedia / starter")
    print(f"Getting {name}: {c['about']}")
    path = hf_hub_download(REPO, c['file'], repo_type='dataset', local_dir=str(folder))
    hf_hub_download(REPO, 'models/voyage-4-nano/qreader_q4.onnx', repo_type='dataset')   # the question reader, cached once
    if make_default:
        cfg = load_config(); cfg['library'] = path; save_config(cfg)
    return path
