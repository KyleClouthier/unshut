# Changelog

## 0.2.3 (December 2026)

- README: estimated savings per million agent questions. No code changes.

## 0.2.2 (December 2026)

- README: second test on new questions (fact and multi-step), and a link to private offline libraries for organizations.
  No code changes.

## 0.2.1 (December 2026)

- Web results come back as plain, readable text: Markdown headings, links and footnote markers from providers are
  cleaned up (for people and for agents).
- The starter library is now named "Unshut Emergency Library".
- Source and changelog links on PyPI.

## 0.2.0 (December 2026)

- `unshut setup starter|wikipedia|complete`: download an official library (resumable), checks disk space first.
- Local-first search: `unshut search --web` and the `Router` API answer from the offline library and use your own web
  search key (Tavily, Brave, Exa, Serper, Perplexity) only when there is no strong match.
- MCP server: `search` (offline), `web_search` (only when a key is set), `savings`, `library_info`; with no `--pack` it
  uses the library chosen by `unshut setup`.
- `unshut savings`: searches answered offline vs paid this month, and the dollars saved. Counts only, never questions.
- `unshut key`, `unshut connect claude`, `unshut info`.
- Every result carries `strong: true/false`.
- The question model is detected from the library's vectors (fixes the August 2026 Wikipedia libraries).
- Pinned `mcp<2` (mcp 2.x renamed FastMCP).

## 0.1.0 (December 2026)

- First release: offline meaning search from one file, `unshut search`, `unshut mcp`, `unshut build`.
