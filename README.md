# Self-Evolving MCP Agent with Qdrant Memory

An AI agent that searches the web when it lacks a capability, writes and registers a reusable **Model Context Protocol (MCP)** tool on the fly, and stores its semantic embedding in **Qdrant** so future similar queries reuse the tool directly.

## Project Structure

```text
self_evolving_mcp_agent/
├── agent.py                  # Main agent loop (Qdrant lookup -> web search -> tool gen -> execution)
├── mcp_registry.py           # Dynamic FastMCP tool loader & registry
├── mcp_server.py             # Optional MCP server entrypoint for external clients
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── .gitignore                # Ignores local DB, .env, and generated tools
├── README.md                 # Setup and usage guide
└── generated_tools/          # Auto-populated with Python MCP tools created by the agent
    └── .gitkeep
```

## Quick Start

1. **Create a virtual environment & install dependencies**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```
   Open `.env` and set your `OPENAI_API_KEY`.

3. **Run the agent**
   ```bash
   python agent.py
   ```
   - **First query** (`"Can you add two numbers 45 and 55?"`): Searches DuckDuckGo, creates `generated_tools/add_two_numbers.py`, registers it with `FastMCP`, and indexes it in `./qdrant_memory`.
   - **Second query** (`"Add 120 and 80"`): Hits Qdrant memory directly and reuses `add_two_numbers` without searching the web.

4. **Optional: Serve learned tools over MCP**
   ```bash
   python mcp_server.py
   ```

## Security Note
This project dynamically imports LLM-generated Python files using `importlib`. For production workloads, run generated tool code inside an isolated sandbox (such as Docker or E2B).
