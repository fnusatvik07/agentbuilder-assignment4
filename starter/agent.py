"""
Trip Planner agent (STARTER SKELETON).

A LangGraph agent that connects to THREE MCP servers at once:
  1. your own Trip Planner server (Streamable HTTP)
  2. the public `time` server  (timezone conversion)
  3. the public `fetch` server (pull destination facts from the web)

Prerequisites:
    pip install langgraph langchain "langchain-mcp-adapters>=0.3" langchain-openai
    # uv must be installed so uvx can launch the public Python servers:
    #   curl -LsSf https://astral.sh/uv/install.sh | sh
    # set a model key in .env (OPENAI_API_KEY=... or ANTHROPIC_API_KEY=...)

Run:
    # terminal 1: start your server
    python server.py
    # terminal 2: run the agent
    python agent.py "Add a 3-night stop in Kyoto to trip 1 and tell me the local time there now"
"""

import asyncio
import os
import sys
from pathlib import Path

from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient

# Load a model key from a local .env if present (no dependency needed).
_env = Path(__file__).parent / ".env"
if _env.exists():
    for line in _env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


MCP_SERVERS = {
    # Your own server, over Streamable HTTP. Start server.py first.
    "trip_planner": {
        "transport": "streamable_http",
        "url": "http://127.0.0.1:8000/mcp",
    },
    # Public server #1: timezone conversion. Python via uvx, no key.
    "time": {
        "command": "uvx",
        "args": ["mcp-server-time"],
        "transport": "stdio",
    },
    # Public server #2: fetch a URL as markdown. Python via uvx, no key.
    "fetch": {
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "transport": "stdio",
    },
}


def pick_model() -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic:claude-sonnet-5"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai:gpt-5.2"
    raise SystemExit("Set OPENAI_API_KEY or ANTHROPIC_API_KEY (in .env or env).")


async def main() -> None:
    question = " ".join(sys.argv[1:]) or (
        "Add a 3-night stop in Kyoto, Japan to trip 1, then tell me the "
        "current local time in Kyoto."
    )

    client = MultiServerMCPClient(MCP_SERVERS)

    # Every tool from all three servers, discovered at runtime.
    tools = await client.get_tools()
    print(f"Discovered {len(tools)} tools: {[t.name for t in tools]}\n")

    agent = create_agent(
        pick_model(),
        tools,
        system_prompt=(
            "You are a travel planning assistant. Use the trip_planner tools to "
            "read and write the user's itinerary, the time tools for local "
            "times and timezones, and fetch to look up facts about places. "
            "Use plain punctuation, no em dashes."
        ),
    )

    print(f"Q: {question}\n{'-' * 60}")
    async for step in agent.astream(
        {"messages": [("user", question)]}, stream_mode="values"
    ):
        step["messages"][-1].pretty_print()


if __name__ == "__main__":
    asyncio.run(main())
