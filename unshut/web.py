"""Bring your own key: when the offline library can't answer, ask a web search provider with YOUR key, straight from
this computer. Unshut never sees the key, the question or the results, and never resells anything.
Keys come from environment variables (or `unshut key <provider> <key>`, stored only in ~/.unshut/config.json)."""
from __future__ import annotations
import json, os, re, urllib.parse, urllib.request
from .catalog import load_config

# Default list prices in US$ per 1,000 searches (Dec 2026, providers' pricing pages; override with `unshut price`).
PROVIDERS = {
    'tavily':     dict(env='TAVILY_API_KEY', price=8.0, site='https://tavily.com'),
    'brave':      dict(env='BRAVE_API_KEY', price=5.0, site='https://brave.com/search/api/'),
    'exa':        dict(env='EXA_API_KEY', price=7.0, site='https://exa.ai'),
    'serper':     dict(env='SERPER_API_KEY', price=1.0, site='https://serper.dev'),
    'perplexity': dict(env='PERPLEXITY_API_KEY', price=5.0, site='https://docs.perplexity.ai'),
}

def configured() -> tuple[str, str] | None:
    """(provider, key) for the first provider with a key, preferring the one chosen with `unshut key`."""
    cfg = load_config(); keys = cfg.get('keys', {}); pref = cfg.get('provider')
    order = ([pref] if pref in PROVIDERS else []) + [p for p in PROVIDERS if p != pref]
    for p in order:
        k = os.environ.get(PROVIDERS[p]['env']) or keys.get(p)
        if k: return p, k
    return None

def price(provider: str) -> float:
    return float(load_config().get('prices', {}).get(provider, PROVIDERS[provider]['price']))

def _req(url, body=None, headers=None, timeout=20):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data, {'Content-Type': 'application/json', 'User-Agent': 'unshut', **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r: return json.loads(r.read() or b'{}')

_MD_LINK = re.compile(r'\[(?:\\\[)?([^\]]*?)(?:\\\])?\]\([^)]*\)')
def clean(text: str) -> str:
    """Provider snippets often arrive as Markdown (headings, links, footnote markers): make them plain, readable text."""
    t = re.sub(r'\[\\\[\d{1,3}\\\]\]\([^)]*\)', '', text or '')   # footnote links like [\[4\]](#ref-4)
    t = re.sub(r'\[\d{1,3}\](?!\()', '', t)              # bare footnote markers like [4] (not [1952](url) links)
    t = _MD_LINK.sub(r'\1', t)                           # [text](url) -> text
    t = re.sub(r'(?m)^\s{0,3}#{1,6}\s*', '', t)          # heading marks
    t = re.sub(r'[*_`]{1,3}', '', t)                     # emphasis and code marks
    return re.sub(r'\s+([.,;:!?])', r'\1', re.sub(r'\s+', ' ', t)).strip()

def search(query: str, k: int = 5, provider: str | None = None, key: str | None = None) -> list[dict]:
    """Web results as [{title, url, text, source}]. Raises RuntimeError if no key is set."""
    if not provider or not key:
        got = configured()
        if not got: raise RuntimeError('No web search key set. Run: unshut key tavily <key>  (or brave, exa, serper, perplexity)')
        provider, key = got
    k = max(1, min(int(k), 10))
    if provider == 'tavily':
        j = _req('https://api.tavily.com/search', {'query': query, 'max_results': k, 'search_depth': 'basic'}, {'Authorization': 'Bearer ' + key})
        rows = [(x.get('title'), x.get('url'), x.get('content')) for x in j.get('results', [])]
    elif provider == 'brave':
        j = _req('https://api.search.brave.com/res/v1/web/search?' + urllib.parse.urlencode({'q': query, 'count': k}),
                 headers={'X-Subscription-Token': key, 'Accept': 'application/json'})
        rows = [(x.get('title'), x.get('url'), x.get('description')) for x in j.get('web', {}).get('results', [])]
    elif provider == 'exa':
        j = _req('https://api.exa.ai/search', {'query': query, 'numResults': k, 'contents': {'text': {'maxCharacters': 800}}}, {'x-api-key': key})
        rows = [(x.get('title'), x.get('url'), x.get('text')) for x in j.get('results', [])]
    elif provider == 'serper':
        j = _req('https://google.serper.dev/search', {'q': query, 'num': k}, {'X-API-KEY': key})
        rows = [(x.get('title'), x.get('link'), x.get('snippet')) for x in j.get('organic', [])]
    elif provider == 'perplexity':
        j = _req('https://api.perplexity.ai/search', {'query': query, 'max_results': k}, {'Authorization': 'Bearer ' + key})
        rows = [(x.get('title'), x.get('url'), x.get('snippet')) for x in j.get('results', [])]
    else:
        raise RuntimeError(f'Unknown provider {provider}')
    return [{'title': clean(t)[:200], 'url': u or '', 'text': clean(s)[:1200], 'source': provider} for t, u, s in rows[:k]]
