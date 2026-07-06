"""Stdio MCP server: deliberate Hermes memory writes/reads for claude-cli turns.

In claude-cli mode Hermes' tool loop is bypassed, so the holographic
`fact_store` tool is unreachable — the model could only get facts persisted
via the narrow session-end regex extractor. This bridge exposes the same
store to the Claude Code subprocess as MCP tools:

    hermes_memory_save(content, category?, tags?)  -> fact_id
    hermes_memory_search(query, limit?)            -> matching facts

Wired by ClaudeCliRunner via --mcp-config (and --strict-mcp-config, so this
is the ONLY MCP server the subprocess sees). Usage:

    python claude_cli_memory_mcp.py <path-to-memory_store.db>

Protocol: newline-delimited JSON-RPC over stdio, MCP 2024-11-05 subset
(initialize / tools/list / tools/call). Hand-rolled deliberately — the only
client is the pinned local claude binary, and zero extra dependencies keeps
per-turn startup cheap.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Import the holographic store from the Hermes checkout this script lives in.
_REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO_ROOT))

from plugins.memory.holographic.retrieval import FactRetriever  # noqa: E402
from plugins.memory.holographic.store import MemoryStore  # noqa: E402

TOOLS = [
    {
        "name": "hermes_memory_save",
        "description": (
            "Save a durable fact to Hermes' persistent memory store. Use for "
            "decisions, project state changes, corrections of wrong beliefs, "
            "and anything a future session must know. One concise fact per "
            "call; write it self-contained (no 'this'/'that' referring to "
            "conversation context)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "The fact, self-contained, <=400 chars."},
                "category": {
                    "type": "string",
                    "description": "One of: general, decision, project_state, user_pref, correction.",
                },
                "tags": {"type": "string", "description": "Optional comma-separated tags."},
            },
            "required": ["content"],
        },
    },
    {
        "name": "hermes_memory_search",
        "description": (
            "Search Hermes' persistent memory store for facts. Use before "
            "assuming project state that isn't in your context."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Keyword query."},
                "limit": {"type": "integer", "description": "Max results (default 5)."},
            },
            "required": ["query"],
        },
    },
]


def _tool_call(store: MemoryStore, retriever: FactRetriever, name: str, args: dict) -> str:
    if name == "hermes_memory_save":
        content = str(args.get("content") or "").strip()
        if not content:
            return "ERROR: content is required"
        fact_id = store.add_fact(
            content[:400],
            category=str(args.get("category") or "general"),
            tags=str(args.get("tags") or ""),
        )
        return f"Saved as fact #{fact_id}."
    if name == "hermes_memory_search":
        query = str(args.get("query") or "").strip()
        if not query:
            return "ERROR: query is required"
        limit = int(args.get("limit") or 5)
        results = retriever.search(query, limit=limit)
        if not results:
            return "No matching facts."
        lines = []
        for r in results:
            content = r.get("content") if isinstance(r, dict) else getattr(r, "content", str(r))
            fid = r.get("fact_id") if isinstance(r, dict) else getattr(r, "fact_id", "?")
            lines.append(f"#{fid}: {content}")
        return "\n".join(lines)
    return f"ERROR: unknown tool {name}"


def main() -> int:
    if len(sys.argv) < 2:
        sys.stderr.write("usage: claude_cli_memory_mcp.py <memory_store.db>\n")
        return 1
    store = MemoryStore(db_path=sys.argv[1])
    retriever = FactRetriever(store=store)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = req.get("method", "")
        req_id = req.get("id")

        if req_id is None:  # notification — no response
            continue

        if method == "initialize":
            result = {
                "protocolVersion": req.get("params", {}).get(
                    "protocolVersion", "2024-11-05"
                ),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "hermes-memory", "version": "1.0.0"},
            }
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            params = req.get("params", {})
            try:
                text = _tool_call(
                    store, retriever,
                    params.get("name", ""),
                    params.get("arguments") or {},
                )
                is_error = text.startswith("ERROR:")
            except Exception as exc:  # never crash the server on a tool bug
                text, is_error = f"ERROR: {exc}", True
            result = {
                "content": [{"type": "text", "text": text}],
                "isError": is_error,
            }
        elif method == "ping":
            result = {}
        else:
            sys.stdout.write(json.dumps({
                "jsonrpc": "2.0", "id": req_id,
                "error": {"code": -32601, "message": f"method not found: {method}"},
            }) + "\n")
            sys.stdout.flush()
            continue

        sys.stdout.write(json.dumps({
            "jsonrpc": "2.0", "id": req_id, "result": result,
        }) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
