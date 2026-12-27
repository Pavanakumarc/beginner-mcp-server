#!/usr/bin/env python3
"""
Beginner MCP Server - no API key, no extra packages (Python standard library only).

MCP = Model Context Protocol. It is the standard way AI apps (Claude, Cursor,
Copilot, LangGraph agents, ...) discover and call external tools.
Think of it like USB for AI: one plug shape, many tools.

This server speaks MCP over stdio using newline-delimited JSON-RPC 2.0,
exactly how a real MCP client talks to a local server. It exposes 3 tools:

  1. calculator       - safely evaluate a maths expression, e.g. "(12 + 8) * 3"
  2. summarize_text   - extractive summary: picks the most important sentences
  3. make_flashcards  - turn "Term: definition" lines into study flashcards

Run it:      python3 server.py        (it then waits for MCP messages on stdin)
Try it fast: python3 demo_client.py   (sends real MCP messages and prints replies)
Test it:     python3 test_server.py
"""

import ast
import json
import operator
import re
import sys
from collections import Counter

SERVER_NAME = "beginner-mcp-server"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"

# ---------------------------------------------------------------- tools ----

_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _eval(node):
    """Evaluate only numbers and maths operators - never arbitrary code."""
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("Only numbers and + - * / // % ** ( ) are allowed.")


def tool_calculator(expression: str) -> str:
    result = _eval(ast.parse(str(expression), mode="eval"))
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return f"{expression} = {result}"


def tool_summarize_text(text: str, max_sentences: int = 2) -> str:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", str(text).strip()) if s.strip()]
    if not sentences:
        return "No text given to summarize."
    max_sentences = max(1, int(max_sentences))
    if len(sentences) <= max_sentences:
        return " ".join(sentences)
    words = Counter(re.findall(r"[a-z0-9]+", str(text).lower()))
    stop = {"the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "it", "for", "on", "with"}
    scored = []
    for i, sentence in enumerate(sentences):
        score = sum(words[w] for w in re.findall(r"[a-z0-9]+", sentence.lower()) if w not in stop)
        scored.append((score, i, sentence))
    best = sorted(sorted(scored, reverse=True)[:max_sentences], key=lambda x: x[1])
    return " ".join(s for _, _, s in best)


def tool_make_flashcards(notes: str) -> str:
    cards = []
    for line in str(notes).splitlines():
        if ":" in line:
            term, definition = line.split(":", 1)
            if term.strip() and definition.strip():
                cards.append(f"Q: What is {term.strip()}?\nA: {definition.strip()}")
    if not cards:
        return "No flashcards made. Write one per line like:  RAG: Retrieval Augmented Generation"
    return "\n\n".join(cards)


TOOLS = [
    {
        "name": "calculator",
        "description": "Safely calculate a maths expression, e.g. (12 + 8) * 3",
        "inputSchema": {
            "type": "object",
            "properties": {"expression": {"type": "string", "description": "Maths expression"}},
            "required": ["expression"],
        },
        "fn": lambda a: tool_calculator(a["expression"]),
    },
    {
        "name": "summarize_text",
        "description": "Summarize a paragraph into its most important sentences",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to summarize"},
                "max_sentences": {"type": "integer", "description": "Sentences in summary (default 2)"},
            },
            "required": ["text"],
        },
        "fn": lambda a: tool_summarize_text(a["text"], a.get("max_sentences", 2)),
    },
    {
        "name": "make_flashcards",
        "description": "Turn 'Term: definition' lines into study flashcards",
        "inputSchema": {
            "type": "object",
            "properties": {"notes": {"type": "string", "description": "One 'Term: definition' per line"}},
            "required": ["notes"],
        },
        "fn": lambda a: tool_make_flashcards(a["notes"]),
    },
]

# ------------------------------------------------------------- MCP core ----


def handle(message: dict):
    """Handle one JSON-RPC message. Returns a reply dict, or None for notifications."""
    method = message.get("method", "")
    msg_id = message.get("id")
    params = message.get("params") or {}

    def result(value):
        return {"jsonrpc": "2.0", "id": msg_id, "result": value}

    def error(code, text):
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": text}}

    if method == "initialize":
        return result({
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        })
    if method.startswith("notifications/"):
        return None  # notifications never get a reply
    if method == "ping":
        return result({})
    if method == "tools/list":
        return result({"tools": [
            {k: tool[k] for k in ("name", "description", "inputSchema")} for tool in TOOLS
        ]})
    if method == "tools/call":
        name, arguments = params.get("name"), params.get("arguments") or {}
        for tool in TOOLS:
            if tool["name"] == name:
                try:
                    text = tool["fn"](arguments)
                    return result({"content": [{"type": "text", "text": text}], "isError": False})
                except Exception as exc:  # tool errors are reported, not crashed on
                    return result({"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True})
        return error(-32602, f"Unknown tool: {name}")
    return error(-32601, f"Method not found: {method}")


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            reply = handle(json.loads(line))
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None,
                     "error": {"code": -32700, "message": "Parse error: send one JSON object per line"}}
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
