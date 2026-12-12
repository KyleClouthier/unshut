"""End-to-end check of the MCP server, started over stdio exactly as an agent starts it (`python -m unshut mcp`).
Lists the tools, calls library_info, search (offline), web_search (only when a key is set) and savings.
usage: python -I test_mcp.py   (uses the library chosen by `unshut setup`; set UNSHUT_HOME to test in a clean folder)"""
import asyncio, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    params = StdioServerParameters(command=sys.executable, args=['-m', 'unshut', 'mcp'], env=dict(os.environ))
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            print('instructions:', (init.instructions or '')[:220].replace('\n', ' '))
            tools = [t.name for t in (await s.list_tools()).tools]; print('tools:', tools)
            info = await s.call_tool('library_info', {}); print('info:', info.content[0].text[:160].replace('\n', ' '))
            res = await s.call_tool('search', {'query': 'how do I treat a burn', 'k': 2})
            first = json.loads(res.content[0].text); print('search:', first['title'], '|', first['section'], '| strong =', first['strong'])
            if 'web_search' in tools:
                wr = await s.call_tool('web_search', {'query': 'who won the 1952 Kalinga Prize', 'k': 2})
                print('web_search:', json.loads(wr.content[0].text)['title'][:80])
            sv = await s.call_tool('savings', {}); print('savings:', sv.content[0].text.replace('\n', ' ')[:200])

asyncio.run(main())
