"""Unshut MCP server: gives AI agents (Claude Code, Claude Desktop, Cursor, any MCP client) an offline library to search
by meaning, free, from a file on this computer. If you set your own web search key, a second tool lets the agent go to
the web only when the library can't answer (local first), and the savings meter counts what that saved.
Run: unshut mcp [--pack path]   (stdio; with no --pack it uses the library chosen by `unshut setup`)"""
from __future__ import annotations
from mcp.server.fastmcp import FastMCP
from . import meter, web
from .catalog import default_library
from .library import Library

def serve(pack_path: str | None = None, model_dir: str | None = None) -> None:
    path = pack_path or default_library()
    if not path: raise SystemExit('No library yet. Run: unshut setup starter   (or wikipedia)')
    lib = Library(path, model_dir); info = lib.info(); has_web = web.configured() is not None
    mcp = FastMCP('unshut', instructions=(
        f"You have an offline library: '{info['name']}' ({info['passages']:,} passages). ALWAYS search it first with "
        "`search`. Results are real passages with their source, licence and date; nothing is generated, so quote and cite "
        "the source. Each result says strong=true/false; if no result is strong or the passages don't answer the question, "
        + ("use `web_search` (the user's own paid key) for that question only." if has_web else
           "say you don't know rather than guess.")))

    @mcp.tool()
    def search(query: str, k: int = 5) -> list[dict]:
        """Search the offline library by meaning. Free, private, works with no internet. Ask in plain words. Returns up
        to k passages (max 20) with title, section, source, licence, date, score, strong and text. strong=false on every
        result usually means the library has no passage that answers the question."""
        meter.record('offline')
        return lib.search(query, max(1, min(int(k), 20)))

    if has_web:
        @mcp.tool()
        def web_search(query: str, k: int = 5) -> list[dict]:
            """Search the live web with the user's own key (this costs the user money). Use ONLY after `search` found no
            strong passage that answers the question, or for news and anything newer than the library. Returns title,
            url, text."""
            provider, key = web.configured()
            meter.record('paid', provider)
            return web.search(query, max(1, min(int(k), 10)), provider, key)

    @mcp.tool()
    def savings() -> dict:
        """This month's searches answered offline vs sent to the paid web provider, and the dollars saved."""
        return meter.report()

    @mcp.tool()
    def library_info() -> dict:
        """Name, build date, passage count, model and size of the library this server searches."""
        return info

    mcp.run()
