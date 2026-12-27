#!/usr/bin/env python3
"""Tests for the beginner MCP server. Run: python3 test_server.py"""

import json
import subprocess
import sys

from server import handle, tool_calculator, tool_make_flashcards, tool_summarize_text


def call(name, arguments):
    reply = handle({"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                    "params": {"name": name, "arguments": arguments}})
    return reply["result"]["content"][0]["text"], reply["result"]["isError"]


def main():
    # initialize handshake
    reply = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert reply["result"]["serverInfo"]["name"] == "beginner-mcp-server", reply
    assert reply["result"]["protocolVersion"] == "2024-11-05", reply

    # notifications get no reply
    assert handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None

    # tools/list shows all 3 tools with schemas
    reply = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = [t["name"] for t in reply["result"]["tools"]]
    assert names == ["calculator", "summarize_text", "make_flashcards"], names
    assert all("inputSchema" in t for t in reply["result"]["tools"])

    # calculator: correct maths, and unsafe code is refused
    text, is_error = call("calculator", {"expression": "(12 + 8) * 3"})
    assert text == "(12 + 8) * 3 = 60" and not is_error, text
    assert tool_calculator("2 ** 10") == "2 ** 10 = 1024"
    text, is_error = call("calculator", {"expression": "__import__('os').system('echo hi')"})
    assert is_error, text

    # summarize picks important sentences, keeps original order
    summary = tool_summarize_text(
        "MCP connects AI apps to tools. AI apps discover tools with MCP. "
        "MCP tools work in many AI apps. Bananas are yellow.", 2)
    assert "Bananas" not in summary and summary.count(".") == 2, summary

    # flashcards from Term: definition lines
    cards = tool_make_flashcards("RAG: Retrieval Augmented Generation\nMCP: Model Context Protocol")
    assert "Q: What is RAG?" in cards and "A: Model Context Protocol" in cards, cards

    # unknown tool / method give clean JSON-RPC errors, no crash
    reply = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "nope", "arguments": {}}})
    assert reply["error"]["code"] == -32602, reply
    reply = handle({"jsonrpc": "2.0", "id": 4, "method": "nope/nope"})
    assert reply["error"]["code"] == -32601, reply

    # end-to-end over real stdin/stdout, like a real MCP client
    proc = subprocess.run(
        [sys.executable, "server.py"],
        input="\n".join(json.dumps(m) for m in [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "calculator", "arguments": {"expression": "7 * 6"}}},
            {"jsonrpc": "2.0", "id": 3, "method": "ping"},
        ]) + "\n",
        capture_output=True, text=True, timeout=10)
    replies = [json.loads(line) for line in proc.stdout.splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3], replies
    assert replies[1]["result"]["content"][0]["text"] == "7 * 6 = 42", replies

    print("All tests passed.")


if __name__ == "__main__":
    main()
