"""Savings meter: counts, on this computer only, how many searches the offline library answered and how many went to a
paid provider, and what that saved at the provider's list price. `unshut savings` shows it. Nothing leaves the machine;
questions are never written down, only counts per month."""
from __future__ import annotations
import json, os, time
from .catalog import home

def _path(): return home() / 'savings.json'

def _load() -> dict:
    try: return json.loads(_path().read_text(encoding='utf-8'))
    except (OSError, ValueError): return {}

def record(kind: str, provider: str | None = None, n: int = 1) -> None:
    """kind: 'offline' (answered from the library) or 'paid' (sent to the provider)."""
    d = _load(); m = time.strftime('%Y-%m'); row = d.setdefault(m, {'offline': 0, 'paid': {}})
    if kind == 'offline': row['offline'] += n
    else: row['paid'][provider or 'unknown'] = row['paid'].get(provider or 'unknown', 0) + n
    p = _path(); tmp = p.with_suffix('.tmp'); tmp.write_text(json.dumps(d, indent=1), encoding='utf-8'); os.replace(tmp, p)

def report(month: str | None = None) -> dict:
    """{month, offline, paid, paid_by_provider, price_per_1000, saved_usd, spent_usd}. 'saved' = offline searches priced as
    if each had been a paid search with your provider (the cost they replaced)."""
    from .web import PROVIDERS, configured, price
    d = _load(); m = month or time.strftime('%Y-%m'); row = d.get(m, {'offline': 0, 'paid': {}})
    got = configured(); prov = got[0] if got else 'tavily'; p = price(prov)
    paid = sum(row['paid'].values()); spent = sum(n * price(pv) / 1000 for pv, n in row['paid'].items() if pv in PROVIDERS)
    return {'month': m, 'offline': row['offline'], 'paid': paid, 'paid_by_provider': row['paid'], 'provider': prov,
            'price_per_1000': p, 'saved_usd': round(row['offline'] * p / 1000, 2), 'spent_usd': round(spent, 2),
            'share_offline': round(row['offline'] / max(1, row['offline'] + paid), 3)}

def months() -> list[str]:
    return sorted(_load())
