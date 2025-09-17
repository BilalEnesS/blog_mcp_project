 ## MCP Agent (Firecrawl MCP + LangGraph)

 This agent uses the hosted Firecrawl MCP (SSE) to fetch web content and a LangGraph flow to summarize it into exactly 5 concise bullet points using an LLM (OpenAI).

 ---

 ### What this delivers
 - Firecrawl MCP integration (Model Context Protocol) via `langchain-mcp-adapters`
 - LangGraph-based agent flow (fetch → summarize)
 - OpenAI LLM integration (`gpt-4o-mini` by default)
 - CLI-free run (environment-driven) with optional `BLOG_URL` override
 - Clean, minimal output in the terminal:
   - Scraped content (truncated preview)
   - Final 5-bullet summary

 ---

 ### Architecture
 - MCP (SSE): `FIRECRAWL_MCP_URL` points to `https://mcp.firecrawl.dev/<FIRECRAWL_API_KEY>/v2/sse`
 - Adapter: `langchain-mcp-adapters` creates an MCP session and loads the `firecrawl_scrape` tool
 - Agent: LangGraph `StateGraph` with a single `process` node that summarizes content
 - LLM: OpenAI Chat Completions (`gpt-4o-mini`, temperature 0.2)

 Data flow:
 1) Fetch (outside the graph for async simplicity) using the MCP `firecrawl_scrape` tool (markdown-first parsing).
 2) Pass the raw text into the LangGraph `process` node.
 3) Summarize to exactly 5 bullet points.

 ---

 ### Requirements
 - Python 3.10+
 - No Node.js required (hosted MCP URL is used)
 - API keys you must provide:
   - Firecrawl API Key (embedded in the hosted MCP URL)
   - OpenAI API Key

 ---

 ### Setup
 1) Install dependencies
 ```bash
 pip install -r requirements.txt
 ```

 2) Configure environment (.env example)
 ```bash
  OPENAI_API_KEY=<YOUR_OPENAI_API_KEY>
  FIRECRAWL_API_KEY=<YOUR_FIRECRAWL_API_KEY>
  FIRECRAWL_MCP_URL=https://mcp.firecrawl.dev/<YOUR_FIRECRAWL_API_KEY>/v2/sse
  BLOG_URL=https://huggingface.co/blog/agents
 ```

 Notes:
 - These are the contents of our .env file. Please define your own API keys and, if you wish to change it, define the blog page as a variable here.
  OPENAI_API_KEY=<YOUR_OPENAI_API_KEY>
  FIRECRAWL_API_KEY=<YOUR_FIRECRAWL_API_KEY>
  FIRECRAWL_MCP_URL=https://mcp.firecrawl.dev/<YOUR_FIRECRAWL_API_KEY>/v2/sse
  BLOG_URL=https://huggingface.co/blog/agents
 - If you change `BLOG_URL`, prefer publicly accessible pages (no login/reg-wall) for best results.

 ---

 ### Run
 Default run (uses `BLOG_URL` if provided, otherwise a safe default in `main.py`):
 ```bash
 python main.py
 ```

 Optional (PowerShell) run with a specific URL:
 ```powershell
 $env:BLOG_URL="https://openai.com/index/content-partnership-with-financial-times/"
 python Bilal_Enes_Soylemez_MCP_Agent_Python_Code.py
 ```

 Output format:
 - A truncated preview of the scraped content
 - A final section:
 ```
 ==== LangGraph RESULT ====
 - bullet 1
 - bullet 2
 - bullet 3
 - bullet 4
 - bullet 5
 ```

 ---

 ### Benchmark focus (covered)
 - “Scrape an AI blog and get information about the content.”
   - We fetch the article via MCP and summarize the key points.
 ---

 ### File naming and deliverables
 - Code: `main.py` (agent entry and flow)
 - Requirements: `requirements.txt`
 - Documentation: `README.md`

 ---

 ### Known limitations
 - Some pages (e.g., reg-walled or heavily dynamic) may return limited markdown; the agent uses a robust markdown-first parse and falls back to JSON truncation when needed.

 ---

 ### Extending the agent
 - Add a `fetch` node to move scraping into the graph and expand the flow to `fetch → parse → summarize`.
 - Add a second `process` node for structured extraction (e.g., title/author/timestamps) to produce JSON output.

 ---

 ### Support
 If anything fails to run:
 - Verify `OPENAI_API_KEY` and `FIRECRAWL_MCP_URL`.
 - Try with a different public blog URL (e.g., `https://huggingface.co/blog/agents`).
 - Ensure your Python is ≥ 3.10 and dependencies are installed.
