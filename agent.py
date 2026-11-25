import json
import os
import uuid
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from duckduckgo_search import DDGS
from ollama import Client
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

from mcp_registry import (
    load_existing_tools,
    register_new_mcp_tool,
    registered_functions,
)

load_dotenv()

# --- Configuration ---
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
QDRANT_PATH = os.getenv("QDRANT_PATH", "./qdrant_memory")
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.75"))
COLLECTION_NAME = "mcp_tools_memory"
TOOL_RESPONSE_FORMAT = {
    "type": "object",
    "properties": {
        "tool_name": {"type": "string"},
        "description": {"type": "string"},
        "args_schema": {
            "type": "object",
            "additionalProperties": {"type": "string"},
        },
        "code": {"type": "string"},
    },
    "required": ["tool_name", "description", "args_schema", "code"],
    "additionalProperties": False,
}

# --- Initialization ---
llm = Client(host=OLLAMA_BASE_URL)
embedder = SentenceTransformer("all-MiniLM-L6-v2")  # 384-dimensional embeddings
qdrant = QdrantClient(path=QDRANT_PATH)

if not qdrant.collection_exists(COLLECTION_NAME):
    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=384, distance=Distance.COSINE),
    )

load_existing_tools()


# --- Memory Functions (Qdrant) ---
def search_memory(query: str, threshold: float = SIMILARITY_THRESHOLD) -> Optional[Dict[str, Any]]:
    """Searches Qdrant for an existing MCP tool matching the user's intent."""
    vector = embedder.encode(query).tolist()
    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=vector,
        limit=1,
    ).points

    if results and results[0].score >= threshold:
        return results[0].payload
    return None


def save_tool_to_memory(tool_name: str, description: str, args_schema: str) -> None:
    """Indexes a newly created MCP tool in Qdrant for future reuse."""
    vector = embedder.encode(description).tolist()
    qdrant.upsert(
        collection_name=COLLECTION_NAME,
        points=[
            PointStruct(
                id=str(uuid.uuid4()),
                vector=vector,
                payload={
                    "tool_name": tool_name,
                    "description": description,
                    "args_schema": args_schema,
                },
            )
        ],
    )


# --- Web Search & Code Generation ---
def web_search(query: str, max_results: int = 3) -> str:
    """Searches DuckDuckGo for logic when no local tool exists."""
    with DDGS() as ddgs:
        results = list(ddgs.text(query, max_results=max_results))
    if not results:
        return "No search results found."
    return "\n".join(f"{r['title']}: {r['body']}" for r in results)


def generate_tool_from_web(user_query: str, search_context: str) -> Dict[str, str]:
    """Uses the LLM to synthesize a reusable Python MCP tool from web search context."""
    prompt = f"""
User request: "{user_query}"
Web search context: "{search_context}"

Write a clean, reusable Python function to solve this category of task.
Return ONLY a valid JSON object with these exact keys:
- "tool_name": snake_case function name (e.g., "add_two_numbers")
- "description": clear 1-sentence description of what the tool does (used for semantic vector search)
- "args_schema": object mapping parameter names to type names (e.g., {{"a": "float", "b": "float"}})
- "code": plain Python source defining exactly one function, named with "tool_name".
Use built-in types only. Do not include imports, Markdown fences, example calls, or other top-level statements.
"""
    response = llm.chat(
        model=OLLAMA_MODEL,
        messages=[{"role": "user", "content": prompt}],
        format=TOOL_RESPONSE_FORMAT,
    )
    tool_data = json.loads(response.message.content)
    tool_data["args_schema"] = json.dumps(tool_data["args_schema"])
    return tool_data


def extract_arguments(user_query: str, args_schema: str) -> Dict[str, Any]:
    """Extracts structured function arguments from a natural language query."""
    prompt = f"""
Extract the arguments for the tool from the user query.
User query: "{user_query}"
Expected schema: {args_schema}
Return ONLY a valid JSON object matching the expected parameter names and types.
"""
    response = llm.chat(
        model=OLLAMA_MODEL,
        messages=[{"role": "user", "content": prompt}],
        format="json",
    )
    return json.loads(response.message.content)


# --- Main Agent Loop ---
def run_agent(user_query: str) -> Any:
    print(f"\nUser: {user_query}")

    # 1. Check Qdrant memory
    cached_tool = search_memory(user_query)

    if cached_tool and cached_tool["tool_name"] in registered_functions:
        tool_name = cached_tool["tool_name"]
        args_schema = cached_tool["args_schema"]
        print(f"[Memory Hit] Reusing MCP tool from Qdrant: '{tool_name}'")
    else:
        print("[Memory Miss] No matching tool found. Searching the web...")
        context = web_search(f"python logic for {user_query}")

        print("[Tool Creation] Generating and registering new MCP tool...")
        tool_data = generate_tool_from_web(user_query, context)
        tool_name = tool_data["tool_name"]
        args_schema = tool_data["args_schema"]

        register_new_mcp_tool(tool_name, tool_data["code"])
        save_tool_to_memory(tool_name, tool_data["description"], args_schema)
        print(f"[Registered] Created MCP tool '{tool_name}' and indexed in Qdrant.")

    # 2. Extract arguments & invoke the tool
    args = extract_arguments(user_query, args_schema)
    func = registered_functions[tool_name]
    result = func(**args)

    print(f"[Result] {tool_name}({args}) -> {result}")
    return result


if __name__ == "__main__":
    # Run 1: Web search -> generates MCP tool -> indexes in Qdrant -> executes
    run_agent("Can you add two numbers 45 and 55?")

    # Run 2: Qdrant memory hit -> skips web search -> reuses MCP tool
    run_agent("Add 120 and 80")
