"""unshut: search a whole library by meaning, offline, from one file. Local first, your own key for the rest.

  unshut setup [starter|wikipedia|complete]   download an official library (resumable) and make it the default
  unshut search "question" [-k 5] [--web]     search offline; --web falls back to your own key when there's no strong match
  unshut key <provider> <key>                 save a web search key (tavily, brave, exa, serper, perplexity), on this computer only
  unshut savings                              searches answered offline vs paid, and what it saved this month
  unshut connect claude                       add Unshut to Claude Code as an MCP server (prints the command for other clients)
  unshut mcp [--pack file]                    run the MCP server (stdio) for AI agents
  unshut build <folder> <out.pack>            turn your own .txt / .md / .pdf files into a library
  unshut info [--pack file]                   what library is set up
"""
import argparse, json, shutil, subprocess, sys, time

def _lib_path(p):
    from .catalog import default_library
    path = p or default_library()
    if not path: raise SystemExit('No library yet. Run: unshut setup starter   (4 MB, one minute)   or   unshut setup complete   (19.4 GB, best answers)')
    return path

def _print_hits(res, offline=True):
    for r in res:
        if offline:
            mark = '' if r.get('strong') else '  (weak match)'
            print(f"{r['title']}: {r['section']}  [{r['score']}]{mark}\n  {r['text'][:300]}{'...' if len(r['text']) > 300 else ''}\n  Source: {r['source']}, {r['licence']}, {r['date']}\n")
        else:
            print(f"{r['title']}\n  {r['url']}\n  {r['text'][:300]}\n")

def main(argv=None):
    ap = argparse.ArgumentParser(prog='unshut', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    st = sub.add_parser('setup', help='download an official library'); st.add_argument('name', nargs='?', default='starter')
    s = sub.add_parser('search', help='search a library'); s.add_argument('question'); s.add_argument('--pack')
    s.add_argument('-k', type=int, default=5); s.add_argument('--json', action='store_true'); s.add_argument('--model-dir')
    s.add_argument('--web', action='store_true', help='if no strong match, ask the web with your own key')
    kk = sub.add_parser('key', help='save a web search key on this computer'); kk.add_argument('provider'); kk.add_argument('key')
    sv = sub.add_parser('savings', help='what local-first search saved'); sv.add_argument('--json', action='store_true'); sv.add_argument('--month')
    c = sub.add_parser('connect', help='add Unshut to an AI agent'); c.add_argument('agent', nargs='?', default='claude')
    m = sub.add_parser('mcp', help='run the MCP server (stdio) for AI agents'); m.add_argument('--pack'); m.add_argument('--model-dir')
    b = sub.add_parser('build', help='build your own library from a folder of .txt, .md and .pdf files')
    b.add_argument('folder'); b.add_argument('out'); b.add_argument('--name'); b.add_argument('--source', default='Own files')
    b.add_argument('--licence', default='see source'); b.add_argument('--model-dir')
    i = sub.add_parser('info', help='what library is set up'); i.add_argument('--pack')
    a = ap.parse_args(argv)

    if a.cmd == 'setup':
        from .catalog import setup
        path = setup(a.name); print(f'Ready: {path}\nTry:   unshut search "how do I treat a burn"'); return
    if a.cmd == 'key':
        from .catalog import load_config, save_config
        from .web import PROVIDERS
        if a.provider not in PROVIDERS: raise SystemExit(f"Provider must be one of: {', '.join(PROVIDERS)}")
        cfg = load_config(); cfg.setdefault('keys', {})[a.provider] = a.key; cfg['provider'] = a.provider; save_config(cfg)
        print(f'Saved your {a.provider} key on this computer only (~/.unshut/config.json). Unshut never sees it.'); return
    if a.cmd == 'savings':
        from .meter import report
        r = report(a.month)
        if a.json: print(json.dumps(r, indent=1)); return
        total = r['offline'] + r['paid']
        print(f"{r['month']}: {total:,} searches. {r['offline']:,} answered offline ({r['share_offline']:.0%}), {r['paid']:,} sent to {r['provider']}.")
        print(f"Saved about ${r['saved_usd']:,.2f} at {r['provider']}'s ${r['price_per_1000']:g} per 1,000 searches. Spent ${r['spent_usd']:,.2f} on paid searches.")
        return
    if a.cmd == 'connect':
        cmd = [sys.executable, '-m', 'unshut', 'mcp']
        if a.agent in ('claude', 'claude-code') and shutil.which('claude'):
            r = subprocess.run(['claude', 'mcp', 'add', '--scope', 'user', 'unshut', '--', *cmd])
            print('Added. Restart Claude Code, then ask it something: it will search your offline library first.' if r.returncode == 0 else 'Claude Code did not accept it; add it by hand (below).')
            if r.returncode == 0: return
        print('Add this MCP server to your agent (stdio):\n  command: ' + cmd[0] + '\n  args:    ' + ' '.join(cmd[1:]))
        print('Claude Code:  claude mcp add --scope user unshut -- ' + ' '.join(cmd))
        print('Cursor / Claude Desktop JSON:\n' + json.dumps({'mcpServers': {'unshut': {'command': cmd[0], 'args': cmd[1:]}}}, indent=1))
        return
    if a.cmd == 'build':
        from .build import build; build(a.folder, a.out, a.name, a.source, a.licence, a.model_dir); return
    if a.cmd == 'mcp':
        from .mcp_server import serve; serve(a.pack, a.model_dir); return
    if a.cmd == 'info':
        from .library import Library
        from .web import configured
        lib = Library(_lib_path(a.pack)); got = configured()
        print(json.dumps({**lib.info(), 'path': lib.path, 'web_fallback': got[0] if got else None}, indent=1)); return

    from .library import Library
    t0 = time.time(); lib = Library(_lib_path(a.pack), a.model_dir); t1 = time.time()
    if a.web:
        from .router import Router
        out = Router(lib).ask(a.question, a.k); t2 = time.time()
        if a.json: print(json.dumps(out, ensure_ascii=False, indent=2)); return
        where = 'the offline library (free)' if out['source'] == 'offline' else f"the web with your {out['provider']} key, because the library had no strong match"
        print(f"Answered in {(t2 - t1) * 1000:.0f} ms from {where}.\n"); _print_hits(out['results'], out['source'] == 'offline'); return
    res = lib.search(a.question, a.k); t2 = time.time()
    from .meter import record; record('offline')
    if a.json: print(json.dumps(res, ensure_ascii=False, indent=2)); return
    print(f"{lib.info()['name']}: {lib.info()['passages']:,} passages. Opened in {t1 - t0:.1f} s, searched in {(t2 - t1) * 1000:.0f} ms.\n")
    _print_hits(res)
    if res and not res[0]['strong']: print('No strong match in this library. Add --web to ask the web with your own key.')

if __name__ == '__main__':
    main(sys.argv[1:])
