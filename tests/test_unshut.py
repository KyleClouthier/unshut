"""Fast tests, no network and no library download: model detection, key handling, provider parsing, the savings meter
and the local-first router (with a fake library). Run: python -m pytest -q"""

import pytest
from unshut import catalog, meter, web
from unshut.library import pack_model, STRONG
from unshut.router import Router

@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv('UNSHUT_HOME', str(tmp_path))
    for p in web.PROVIDERS.values(): monkeypatch.delenv(p['env'], raising=False)
    return tmp_path

def test_pack_model_uses_vector_size():
    assert pack_model({'model': 'Snowflake/snowflake-arctic-embed-xs'}, 1024) == 'voyageai/voyage-4-nano'
    assert pack_model({'model': 'voyageai/voyage-4-nano'}, 384) == 'Snowflake/snowflake-arctic-embed-xs'
    assert pack_model({'model': 'voyageai/voyage-4-nano'}, None) == 'voyageai/voyage-4-nano'
    assert set(STRONG) == {'voyageai/voyage-4-nano', 'Snowflake/snowflake-arctic-embed-xs'}

def test_keys_env_beats_nothing_and_config_prefers_chosen(monkeypatch):
    assert web.configured() is None
    cfg = catalog.load_config(); cfg['keys'] = {'brave': 'b-key', 'exa': 'e-key'}; cfg['provider'] = 'exa'; catalog.save_config(cfg)
    assert web.configured() == ('exa', 'e-key')
    monkeypatch.setenv('TAVILY_API_KEY', 't-key')
    assert web.configured() == ('exa', 'e-key')          # the chosen provider stays first
    cfg['provider'] = None; catalog.save_config(cfg)
    assert web.configured() == ('tavily', 't-key')        # then the default order

@pytest.mark.parametrize('provider,payload,expect', [
    ('tavily', {'results': [{'title': 'T', 'url': 'u', 'content': 'c'}]}, ('T', 'u', 'c')),
    ('brave', {'web': {'results': [{'title': 'B', 'url': 'u', 'description': 'd'}]}}, ('B', 'u', 'd')),
    ('exa', {'results': [{'title': 'E', 'url': 'u', 'text': 'x'}]}, ('E', 'u', 'x')),
    ('serper', {'organic': [{'title': 'S', 'link': 'u', 'snippet': 's'}]}, ('S', 'u', 's')),
    ('perplexity', {'results': [{'title': 'P', 'url': 'u', 'snippet': 'p'}]}, ('P', 'u', 'p')),
])
def test_provider_parsing(monkeypatch, provider, payload, expect):
    monkeypatch.setattr(web, '_req', lambda *a, **k: payload)
    r = web.search('q', 3, provider, 'key')[0]
    assert (r['title'], r['url'], r['text'], r['source']) == (*expect, provider)

def test_clean_markdown_snippets():
    raw = '# Kalinga Prize\n## Origins\nfunded it.[\\[4\\]](#ref-4) The first **prize** went in [1952](https://x.y) to de Broglie [7].'
    assert web.clean(raw) == 'Kalinga Prize Origins funded it. The first prize went in 1952 to de Broglie.'

def test_no_key_raises():
    with pytest.raises(RuntimeError): web.search('q')

def test_meter_counts_and_prices(monkeypatch):
    monkeypatch.setenv('BRAVE_API_KEY', 'k')
    for _ in range(3): meter.record('offline')
    meter.record('paid', 'brave')
    r = meter.report()
    assert (r['offline'], r['paid'], r['provider']) == (3, 1, 'brave')
    assert r['saved_usd'] == round(3 * 5.0 / 1000, 2) and r['share_offline'] == 0.75

class FakeLib:
    def __init__(self, strong): self.strong = strong
    def search(self, q, k): return [{'title': 't', 'section': '', 'score': 0.9 if self.strong else 0.2, 'strong': self.strong, 'text': 'x'}]

def test_router_stays_offline_on_strong_match(monkeypatch):
    monkeypatch.setenv('TAVILY_API_KEY', 'k'); called = []
    monkeypatch.setattr(web, 'search', lambda *a, **k: called.append(1) or [])
    assert Router(FakeLib(True)).ask('q')['source'] == 'offline' and not called

def test_router_goes_to_web_only_when_weak_and_keyed(monkeypatch):
    assert Router(FakeLib(False)).ask('q')['source'] == 'offline'         # no key: the library still answers
    monkeypatch.setenv('TAVILY_API_KEY', 'k')
    monkeypatch.setattr(web, 'search', lambda *a, **k: [{'title': 'w', 'url': 'u', 'text': 't', 'source': 'tavily'}])
    out = Router(FakeLib(False)).ask('q')
    assert out['source'] == 'web' and out['provider'] == 'tavily' and out['offline_results']
    assert meter.report()['paid'] == 1

def test_router_survives_web_failure(monkeypatch):
    monkeypatch.setenv('TAVILY_API_KEY', 'k')
    def boom(*a, **k): raise OSError('down')
    monkeypatch.setattr(web, 'search', boom)
    out = Router(FakeLib(False)).ask('q')
    assert out['source'] == 'offline' and 'web_error' in out
