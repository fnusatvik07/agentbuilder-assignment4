# Public MCP servers you can connect (verified no-auth)

All of these were checked on **2026-07-05** and need **no API key**. Pick at
least two for your agent. `fetch` and `time` are the safest choices and work
for every project.

Drop any of these straight into a `MultiServerMCPClient` config dict.

## The uvx vs npx gotcha (read this first)

MCP servers are written in different languages. Some are **Python** (you launch
them with `uvx`, which comes with [`uv`](https://docs.astral.sh/uv/)). Some are
**Node** (you launch them with `npx`, which comes with Node.js). Many directory
pages label these wrong. You need **both `uv` and Node installed**.

```bash
# install uv (macOS / Linux)
curl -LsSf https://astral.sh/uv/install.sh | sh
# Node: install from https://nodejs.org  (gives you npx)
```

- **Python servers (`uvx`):** fetch, time, duckduckgo, wikipedia
- **Node servers (`npx`):** filesystem, memory, sequential-thinking, everything

## The config snippets

```python
from langchain_mcp_adapters.client import MultiServerMCPClient

client = MultiServerMCPClient({
    # ---- your own server (Streamable HTTP) ----
    "trip_planner": {
        "transport": "streamable_http",
        "url": "http://127.0.0.1:8000/mcp",
    },

    # ---- public servers: pick at least TWO ----

    # Fetch a URL, get clean markdown back. Python via uvx. No key.
    "fetch": {
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "transport": "stdio",
    },

    # Current time and timezone conversion. Python via uvx. No key.
    "time": {
        "command": "uvx",
        "args": ["mcp-server-time"],
        "transport": "stdio",
    },

    # Keyless web search. Python via uvx. No key.
    "ddg": {
        "command": "uvx",
        "args": ["duckduckgo-mcp-server"],
        "transport": "stdio",
    },

    # Search and read Wikipedia. Python via uvx. No key.
    "wikipedia": {
        "command": "uvx",
        "args": ["wikipedia-mcp"],
        "transport": "stdio",
    },

    # Ask questions about any public GitHub repo. REMOTE HTTP. No key, no account.
    "deepwiki": {
        "url": "https://mcp.deepwiki.com/mcp",
        "transport": "streamable_http",
    },

    # Read and write files under one allowed folder. Node via npx. No key.
    # NOTE: you MUST pass a real existing directory, or the server exits.
    "filesystem": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp/workshop"],
        "transport": "stdio",
    },
})

tools = await client.get_tools()   # feed these into create_agent(...)
```

## Per-server notes and known issues

| Server | Command / URL | Notes |
| --- | --- | --- |
| **fetch** | `uvx mcp-server-fetch` | Rock solid. On Windows, if it hangs, add `"env": {"PYTHONIOENCODING": "utf-8"}`. |
| **time** | `uvx mcp-server-time` | Rock solid. Great for "what's the local time in X", timezone math, date ranges. |
| **duckduckgo** | `uvx duckduckgo-mcp-server` | The `nickclyde` Python package. Rate limited to about 1 request/second; under a whole class hitting it at once you may see occasional empty results. Add a retry or stagger. Ignore the npm look-alikes. |
| **wikipedia** | `uvx wikipedia-mcp` | The `Rudra-ravi` package. Several same-named packages exist; this is the reliable one. Node alternative: `npx @shelm/wikipedia-mcp-server`. |
| **deepwiki** | `https://mcp.deepwiki.com/mcp` | The best keyless **remote** server. No install at all. Good for "explain this GitHub repo". |
| **filesystem** | `npx -y @modelcontextprotocol/server-filesystem /tmp/workshop` | Node. **Must** be given an existing directory argument, or it exits immediately. Create the folder first: `mkdir -p /tmp/workshop`. |
| **sequential-thinking** | `npx -y @modelcontextprotocol/server-sequential-thinking` | Node. The package name is **hyphenated**; `server-sequentialthinking` (no hyphens) 404s. |
| **memory** | `npx -y @modelcontextprotocol/server-memory` | Node. A persistent knowledge graph the agent can write to and read from. |

## Servers that need a free key (allowed, but flagged)

If you want these, sign up for the free key and put it in `.env`. Do not commit
the key.

- **Brave Search** (`npx -y @brave/brave-search-mcp-server`, needs
  `BRAVE_API_KEY`, free tier ~2,000 queries/month):
  https://brave.com/search/api/
- **GitHub** (official, needs a personal access token): the official GitHub MCP
  server for repos, issues, and PRs.
- **Context7** (docs): anonymous access is now heavily rate limited, so get the
  free key if you use it.

## Where to find more

- Official registry: https://registry.modelcontextprotocol.io
- awesome-mcp-servers: https://github.com/punkpeye/awesome-mcp-servers
- Glama: https://glama.ai/mcp/servers
- Smithery: https://smithery.ai
- mcp.so: https://mcp.so

When you pick a server from a directory, check its README for the real launch
command (uvx vs npx) and whether it needs a key **before** you wire it into your
agent.
