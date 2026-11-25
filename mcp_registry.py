import os
import importlib.util
from typing import Callable, Dict
from fastmcp import FastMCP

TOOLS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_tools")
os.makedirs(TOOLS_DIR, exist_ok=True)

mcp = FastMCP("SelfEvolvingAgent")
registered_functions: Dict[str, Callable] = {}


def register_new_mcp_tool(tool_name: str, code: str) -> Callable:
    """Saves generated Python code to disk and dynamically registers it as an MCP tool."""
    code_lines = code.strip().splitlines()
    if len(code_lines) >= 3 and code_lines[0].strip().startswith("```") and code_lines[-1].strip() == "```":
        code = "\n".join(code_lines[1:-1]).strip()

    file_path = os.path.join(TOOLS_DIR, f"{tool_name}.py")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(code.strip() + "\n")

    spec = importlib.util.spec_from_file_location(tool_name, file_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load generated tool module: {tool_name}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if not hasattr(module, tool_name):
        raise AttributeError(f"Function '{tool_name}' not found in generated code.")

    func = getattr(module, tool_name)
    mcp.tool()(func)
    registered_functions[tool_name] = func
    return func


def load_existing_tools() -> None:
    """Reloads all previously generated MCP tools from disk on startup."""
    if not os.path.exists(TOOLS_DIR):
        return

    for filename in sorted(os.listdir(TOOLS_DIR)):
        if filename.endswith(".py") and not filename.startswith("_"):
            tool_name = filename[:-3]
            file_path = os.path.join(TOOLS_DIR, filename)
            try:
                spec = importlib.util.spec_from_file_location(tool_name, file_path)
                if spec is None or spec.loader is None:
                    continue
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                if hasattr(module, tool_name):
                    func = getattr(module, tool_name)
                    mcp.tool()(func)
                    registered_functions[tool_name] = func
            except Exception as exc:
                print(f"[Warning] Failed to reload tool '{tool_name}': {exc}")
