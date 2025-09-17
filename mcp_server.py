import json
import os
import asyncio
import logging
import warnings
from dotenv import load_dotenv
from langchain_mcp_adapters.sessions import create_session
from langchain_mcp_adapters.tools import load_mcp_tools
from openai import OpenAI
from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional

load_dotenv()

# Silence verbose warnings/logs from SSE/pydantic while running the agent
warnings.filterwarnings("ignore")
logging.getLogger().setLevel(logging.ERROR)

FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")
FIRECRAWL_MCP_URL = os.getenv("FIRECRAWL_MCP_URL", (f"https://mcp.firecrawl.dev/{FIRECRAWL_API_KEY}/v2/sse" if FIRECRAWL_API_KEY else ""))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

if not FIRECRAWL_MCP_URL:
    raise RuntimeError("FIRECRAWL_MCP_URL must be set (e.g. https://mcp.firecrawl.dev/<KEY>/v2/sse)")


async def call_mcp_tool_async(tool_names: list[str], arguments: dict):
    connection = {
        "transport": "sse",
        "url": FIRECRAWL_MCP_URL,
        "headers": {"Authorization": f"Bearer {FIRECRAWL_API_KEY}"} if FIRECRAWL_API_KEY else {},
    }
    async with create_session(connection) as session:
        tools = await load_mcp_tools(session=session)
        tool = next((t for t in tools if getattr(t, "name", "") in tool_names), None)
        if tool is None:
            raise RuntimeError(f"MCP tool not found: {tool_names}")
        if hasattr(tool, "ainvoke"):
            return await tool.ainvoke(arguments)
        return tool.invoke(arguments)


# ==== LangGraph-based mini agent ====
class AgentState(TypedDict, total=False):
    url: str
    raw_text: Optional[str]
    result: Optional[str]


async def lg_node_fetch(state: AgentState) -> AgentState:
    url = state.get("url", "")
    result = await call_mcp_tool_async(["firecrawl_scrape", "scrape"], {"url": url, "formats": ["markdown"], "onlyMainContent": True})
    text = None
    if isinstance(result, dict):
        items = result.get("content") or []
        if items and isinstance(items, list) and isinstance(items[0], dict):
            text = items[0].get("text")
    if not text and isinstance(result, str):
        text = result
    state["raw_text"] = (text or "").strip()
    return state


def lg_node_summarize(state: AgentState) -> AgentState:
    if not OPENAI_API_KEY:
        state["result"] = "OPENAI_API_KEY is required"
        return state
    text = (state.get("raw_text") or "").strip()
    if not text:
        state["result"] = "No content to summarize (scraped text is empty)."
        return state
    try:
        client = OpenAI(api_key=OPENAI_API_KEY)
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.2,
            messages=[
                {"role": "system", "content": "Summarize the blog in exactly 5 concise bullet points. No preamble."},
                {"role": "user", "content": text[:6000]},
            ],
        )
        summary = resp.choices[0].message.content if resp and getattr(resp, 'choices', None) else ""
        state["result"] = (summary or "(summary not found)").strip()
    except Exception as e:
        state["result"] = f"Summary error: {e}"
    return state

def run_langgraph_blog_summary(url: str):
    # Do MCP fetch outside the graph to avoid async conflicts
    result = asyncio.run(call_mcp_tool_async(["firecrawl_scrape", "scrape"], {"url": url, "formats": ["markdown"], "onlyMainContent": True}))
    text = ""
    if isinstance(result, dict):
        items = result.get("content") or []
        if items and isinstance(items, list) and isinstance(items[0], dict):
            text = items[0].get("text") or items[0].get("markdown")
        if not text:
            text = result.get("markdown") or ""
    elif isinstance(result, str):
        text = result
    text = (text or "").strip()
    if not text:
        # Fallback: shorten JSON and summarize (some sites return limited content)
        try:
            text = json.dumps(result)[:6000]
        except Exception:
            text = ""

    # Show scraped content (truncated) for visibility
    print("\n==== Scraped Content (truncated) ====")
    print((text or ""))
    print("\n==== End Scraped Content ====\n")

    graph = StateGraph(AgentState)
    graph.add_node("process", lg_node_summarize)
    graph.set_entry_point("process")
    app = graph.compile()
    state: AgentState = {"url": url, "raw_text": text or ""}
    final_state = asyncio.run(app.ainvoke(state))
    print("\n==== LangGraph RESULT ====")
    if isinstance(final_state, dict):
        print(final_state.get("result") or "(empty)")
    else:
        print(final_state or "(empty)")


# --- RUN ---

blog_url = os.getenv("BLOG_URL", "https://blogboard.io/source-feed/source/openai-blog")
run_langgraph_blog_summary(blog_url)