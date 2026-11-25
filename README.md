# Self-Evolving MCP Agent with Qdrant Memory

An AI agent that searches the web when it lacks a capability, writes and registers a reusable **Model Context Protocol (MCP)** tool on the fly, and stores its semantic embedding in **Qdrant** so future similar queries reuse the tool directly.

## Project Structure

```text
self_evolving_mcp_agent/
├── agent.py                  # Main agent loop (Qdrant lookup -> web search -> tool gen -> execution)
├── api.py                    # Local HTTP API for the Vue showcase
├── mcp_registry.py           # Dynamic FastMCP tool loader & registry
├── mcp_server.py             # Optional MCP server entrypoint for external clients
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── .gitignore                # Ignores local DB, .env, and generated tools
├── README.md                 # Setup and usage guide
├── frontend/                 # Vue 3 + Vite showcase interface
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

2. **Start Ollama and configure environment variables**
   Install Ollama, then download the default model:
   ```bash
   ollama pull qwen2.5:0.5b
   ```

   ```bash
   cp .env.example .env
   ```
   The defaults connect to Ollama at `http://localhost:11434` using `qwen2.5:0.5b`.
   Set `OLLAMA_BASE_URL` or `OLLAMA_MODEL` in `.env` if you want to use a different local
   Ollama server or model.

3. **Run the agent**
   ```bash
   python agent.py
   ```
   - A new request searches DuckDuckGo, generates and registers a Python MCP tool under `generated_tools/`, and indexes its description in `./qdrant_memory`.
   - Similar future requests can reuse a registered tool when their semantic match clears `SIMILARITY_THRESHOLD`.

4. **Run the Vue showcase**
   Install the Python API dependencies from the project root:
   ```powershell
   .\.venv\Scripts\pip.exe install -r requirements.txt
   .\.venv\Scripts\python.exe api.py
   ```

   In another terminal, start the Vue development server:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
   Open the local URL printed by Vite (usually `http://localhost:5173`). The interface
   sends requests to the local Ollama-backed agent through the API.

   To serve a production build from the Python API instead:
   ```powershell
   cd frontend
   npm run build
   cd ..
   .\.venv\Scripts\python.exe api.py
   ```
   Then open `http://127.0.0.1:8000`.

5. **Optional: Serve learned tools over MCP**
   ```bash
   python mcp_server.py
   ```

## Security Note
This project dynamically imports LLM-generated Python files using `importlib`. For production workloads, run generated tool code inside an isolated sandbox (such as Docker or E2B).
