# unshut

**[Unshut](https://unshut.org) is a free app that answers with no internet.** First aid, maps, survival manuals and all of
Wikipedia, saved on your phone. No account, no ads. Built by one developer in Petawawa, Ontario.
Get it at **[unshut.org](https://unshut.org)**

There's also a full Android app, one file with no app store, at **[unshut.org/android](https://unshut.org/android)**. It's 496 MB with everything it needs inside, including the voice reader, so you can ask out loud with no signal from the first minute.

**What's open here:** the reader that searches a library, the file format, and a simple builder for your own files, all under
Apache 2.0. You can check exactly how results are found.

**What isn't:** the app itself, and the tool that builds the largest libraries.

## For developers

Search a whole library by meaning, offline, from one file on your own computer. For AI agents, search the free offline library
first, and only pay for web search when it can't answer.

Unshut fits all of English Wikipedia (32.5 million passages) in one file that answers in under a second on a phone with no
internet. This package is the open, free part: the reader, the MCP server and a simple builder for your own files.
Need your organization's documents as a private offline library? See [Unshut for organizations](https://unshut.org/organizations).

![unshut answering offline, then from the web with your own key, then showing the savings](https://raw.githubusercontent.com/KyleClouthier/unshut/main/docs/demo.gif)

```bash
pip install unshut
unshut setup starter                 # 4 MB emergency library, ready in a minute
unshut search "how do I treat a burn"
```

```text
Emergency Basics: 9,225 passages. Opened in 0.8 s, searched in 14 ms.

First Aid/Burns: Thermal burns  [0.736]
  You must stop the burning by removing the person from the source of the burn ... Cool the burn with copious
  amounts of pure water until the pain is relieved ...
  Source: Wikibooks, CC BY-SA 4.0, 2020-12-04
```

Every result is a real passage with its title, section, source, licence and date. Nothing is generated.

## Libraries

| `unshut setup ...` | What | Size |
|---|---|---|
| `starter` | Emergency library: first aid, safe water, storms, fire, power outages | 4 MB |
| `wikipedia` | All of English Wikipedia, August 2026: 32.5 million passages, first aid kept whole | 9.7 GB |
| `complete` | The same, every passage in full. **Recommended for agents on laptops and servers** | 19.4 GB |

In our test the complete edition answered 49 of 100 hard questions on its own, the phone edition 41.

Downloads resume if the connection drops. Libraries are hosted free on Hugging Face
(`Rapscallion123/unshut-libraries`). The question reader (a small open model) is downloaded once and then runs on your
CPU: no GPU, no server, no account. On a laptop, a search of all 32.5 million Wikipedia passages takes about 40-90 ms.

### The app's 37 optional libraries

The same reader opens every library the app uses. Download one from
[Hugging Face](https://huggingface.co/datasets/Rapscallion123/unshut-libraries) and search it:

```python
from huggingface_hub import hf_hub_download
from unshut import Library

path = hf_hub_download("Rapscallion123/unshut-libraries", "bushcraft-app.pack", repo_type="dataset")
lib = Library(path)
lib.search("how do I start a fire in the rain", k=3)
```

<details><summary>All 37 libraries</summary>

| Library | File | Size |
|---|---|---|
| Health library (MedlinePlus) | `medline-app.pack` | 7 MB |
| School library (OpenStax) | `school-app.pack` | 25 MB |
| Aviation maintenance library | `faa-amt-handbooks-app.pack` | 8 MB |
| The Bible | `bible-web-app.pack` | 8 MB |
| Nuclear emergency library | `nuclear-app.pack` | 6 MB |
| Home canning | `canning-app.pack` | 5 MB |
| Wilderness survival and bushcraft | `bushcraft-app.pack` | 6 MB |
| Disaster response (FEMA CERT) | `cert-app.pack` | 5 MB |
| Cookbook (3,900 recipes) | `cookbook-app.pack` | 7 MB |
| Pantry cookbook (150 recipes) | `pantry-app.pack` | 5 MB |
| Repair guides (iFixit) | `ifixit-app.pack` | 106 MB |
| Ham radio Q&A | `ham-app.pack` | 11 MB |
| Outdoors and camping Q&A | `outdoors-app.pack` | 14 MB |
| Cooking Q&A | `cooking-app.pack` | 30 MB |
| Gardening Q&A | `gardening-app.pack` | 19 MB |
| Home repair and DIY Q&A | `diy-app.pack` | 93 MB |
| World travel guide (Wikivoyage) | `wikivoyage-app.pack` | 177 MB |
| Founding documents (USA) | `founding-docs-app.pack` | 6 MB |
| Swiss civil protection (Alertswiss) | `swiss-app.pack` | 5 MB |
| Herbal medicine and wild plants | `herbal-app.pack` | 7 MB |
| Care with no doctor (Ship's Medicine Chest) | `nodoctor-app.pack` | 5 MB |
| Hunting, trapping and firearms | `hunting-app.pack` | 6 MB |
| Medicine labels (FDA) | `meds-app.pack` | 6 MB |
| Army first aid (2026) | `armyfirstaid-app.pack` | 5 MB |
| Map and compass (Army) | `landnav-app.pack` | 5 MB |
| Build and fix: carpentry and plumbing (Army) | `buildfix-app.pack` | 5 MB |
| Cold weather and camp sanitation (Army) | `coldcamp-app.pack` | 5 MB |
| English dictionary | `dictionary-app.pack` | 51 MB |
| Farming and livestock | `farm-app.pack` | 8 MB |
| Canadian emergency guides (English and French) | `canada-app.pack` | 6 MB |
| Plants, animals and mushrooms (Wikipedia, 73,786 articles) | `species-app.pack` | 80 MB |
| Pets, horses and other animals | `pets-app.pack` | 7 MB |
| Coping after a disaster | `coping-app.pack` | 5 MB |
| Weather and storms | `weather-app.pack` | 5 MB |
| Off-grid know-how (Appropedia) | `appropedia-app.pack` | 29 MB |
| Trade skills by hand | `trades-app.pack` | 9 MB |
| How-to and school books (Wikibooks) | `wikibooks-app.pack` | 11 MB |

</details>

Licences differ from library to library, and some don't allow commercial use. Every passage carries its own source and licence.
The full list is at [unshut.org/sources](https://unshut.org/sources).

## For AI agents: local first, your own key for the rest

```bash
unshut setup complete               # 19.4 GB; or "wikipedia" (9.7 GB) if disk is tight
unshut key tavily tvly-...           # optional: or brave, exa, serper, perplexity
unshut connect claude                # adds Unshut to Claude Code (prints the setup for Cursor and Claude Desktop)
```

The MCP server gives your agent:

| Tool | What it does | Cost |
|---|---|---|
| `search` | Meaning search over the offline library. Every result says `strong: true/false` | Free, private, offline |
| `web_search` | Only if you set a key: your own web search provider, for questions the library can't answer | Your provider's price |
| `savings` | Searches answered offline vs paid this month, and dollars saved | |
| `library_info` | Which library is loaded | |

The agent is told to search the library first and to use the web only when no passage answers.

[![KyleClouthier/unshut MCP server](https://glama.ai/mcp/servers/KyleClouthier/unshut/badges/score.svg)](https://glama.ai/mcp/servers/KyleClouthier/unshut)

The Unshut MCP server is listed on [Glama](https://glama.ai/mcp/servers/KyleClouthier/unshut), where you can browse its tools,
check its quality score and test it online with the [MCP Inspector](https://glama.ai/mcp/inspector) before installing.

**In our test** (100 random SimpleQA questions, one AI model, December 2026; [full results](https://unshut.org/developers)):

| Setup | Correct of 100 | Paid searches |
|---|---|---|
| Paid web search alone (Tavily) | 70 | 77 |
| **Unshut first, web only when needed** | **74** | **37** |
| Unshut alone, offline (complete Wikipedia edition) | 49 | 0 |
| Unshut alone, offline (phone edition) | 41 | 0 |
| The AI alone, no search | 16 | 0 |

**Second test, new questions** (December 13, 2026: 100 fresh SimpleQA questions none of the above, plus 50 harder multi-step
questions from Google's FRAMES set; same agent, complete Wikipedia edition, local first computed from the two runs):

| Setup | Fact questions (100) | Multi-step questions (50) |
|---|---|---|
| Paid web search alone (Tavily) | 68 correct, 73 paid searches | 36 correct, 112 paid searches |
| **Unshut first, web only when needed** | **66 correct, 37 paid searches (-49%)** | **36 correct, 21 paid searches (-81%)** |
| Unshut alone, offline | 43 | 32 |
| The AI alone, no search | 27 | 16 |

So: about the same accuracy as paid web search, with half to four fifths fewer paid searches. One run each. At $8 per
1,000 web searches that is about $2,900 to $14,600 saved per million agent questions.

Where we lose: news and anything newer than the library, and the long tail of the web. That's what the web fallback
is for.

## Without an agent

```bash
unshut search "who won the 1952 Kalinga Prize" --web   # library first; the web only if there's no strong match
unshut savings
```

```text
2026-12: 1,240 searches. 1,031 answered offline (83%), 209 sent to tavily.
Saved about $8.25 at tavily's $8 per 1,000 searches. Spent $1.67 on paid searches.
```

In Python:

```python
from unshut import Library, Router

lib = Library("~/.unshut/libraries/wikipedia-en-nano-2026-08-v2b.pack")
lib.search("how do vaccines work", k=5)          # real passages, best first

Router(lib).ask("what happened in the news today")  # {'source': 'offline' | 'web', 'results': [...]}
```

## LangChain and LlamaIndex

Drop-in retrievers, tested: [`examples/langchain_retriever.py`](examples/langchain_retriever.py) and
[`examples/llamaindex_retriever.py`](examples/llamaindex_retriever.py). Each returns real passages with title, section,
source, licence, date and score. Set `strong_only=True` to drop weak matches so your chain can fall back to the web.

```python
retriever = UnshutRetriever(library=Library(default_library()), k=5)
docs = retriever.invoke("how do I treat a burn")
```

## Your own library

Turn a folder of `.txt`, `.md` or `.pdf` files into a library you can search the same way (nothing leaves your computer):

```bash
unshut build ./my-manuals manuals.pack --name "Shop manuals"
unshut search "how do I bleed the brakes" --pack manuals.pack
```

## Privacy

- Searching a library happens entirely on your computer. Nothing is sent anywhere.
- Web keys are read from environment variables or `~/.unshut/config.json` (owner-only). Web searches go straight from
  your computer to your provider. Unshut never sees your key, your questions or the results, and never resells anything.
- The savings meter keeps counts per month in `~/.unshut/savings.json`, never the questions.

## Open core

The file format, the reader, this package, the MCP server and the simple library builder are Apache-2.0. The app is not
open source. The
large-scale index builder (the compression behind the Wikipedia libraries, which beats Google's ScaNN at the same size
in our benchmarks) is not open.

Wikipedia content: Wikipedia contributors, CC BY-SA 4.0. Emergency library sources and licences: https://unshut.org/sources

## Links

- Free app for phones (ask out loud, or point the camera at a plant, an animal or a tool, over 800,000 names offline, or save a family meeting place on the map): https://unshut.org/app
- Developers: https://unshut.org/developers
- Private offline libraries for organizations: https://unshut.org/organizations
- Support the project: https://unshut.org/join
