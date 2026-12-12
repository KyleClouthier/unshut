"""Local first: answer from the offline library; only when it has no strong match, ask the web with YOUR key.
In our test (100 SimpleQA questions, one AI model, Dec 2026) searching the library first and the web only when needed
gave 74 correct answers against 70 for paid web search alone, with half the paid searches.
AI agents get the same thing through the MCP server (they decide themselves when the library didn't answer)."""
from __future__ import annotations
from . import meter, web
from .library import Library

class Router:
    """r = Router('wiki.pack'); r.ask('who won the 1952 Kalinga Prize')  -> {'source': 'offline'|'web', 'results': [...]}"""
    def __init__(self, library: str | Library, model_dir: str | None = None, web_fallback: bool = True):
        self.lib = Library(library, model_dir) if isinstance(library, str) else library   # a path, a Library, or anything with .search
        self.web_fallback = web_fallback

    def ask(self, question: str, k: int = 5) -> dict:
        res = self.lib.search(question, k)
        strong = bool(res and res[0]['strong'])
        if strong or not self.web_fallback or not web.configured():
            meter.record('offline')
            return {'source': 'offline', 'strong': strong, 'results': res}
        provider, key = web.configured()
        try:
            w = web.search(question, k, provider, key)
        except Exception as e:                      # the web is down or the key failed: the library still answers
            meter.record('offline')
            return {'source': 'offline', 'strong': False, 'results': res, 'web_error': str(e)}
        meter.record('paid', provider)
        return {'source': 'web', 'provider': provider, 'strong': False, 'results': w, 'offline_results': res}
