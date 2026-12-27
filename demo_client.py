#!/usr/bin/env python3
"""Demo MCP client: starts server.py and talks to it like a real AI app would.

Run:  python3 demo_client.py
No API key and no extra packages needed.
"""

import json
import subprocess
import sys


def send(proc, message):
    print("\n>>>", json.dumps(message))
    proc.stdin.write(json.dumps(message) + "\n")
    proc.stdin.flush()
    if "id" not in message:  # notification: no reply comes back
        return None
    reply = json.loads(proc.stdout.readline())
    print("<<<", json.dumps(reply, indent=2))
    return reply


def main():
    proc = subprocess.Popen(
        [sys.executable, "server.py"], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, text=True,
    )
    try:
        # 1. Handshake every MCP client does first
        send(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "demo-client", "version": "1.0.0"}}})
        send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})

        # 2. Ask the server which tools it has
        send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})

        # 3. Call each tool once
        send(proc, {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "calculator", "arguments": {"expression": "(12 + 8) * 3"}}})
        send(proc, {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
            "name": "summarize_text", "arguments": {
                "text": ("MCP is a standard protocol for AI tools. "
                         "AI apps use MCP to discover tools. "
                         "With MCP, one server works in many AI apps. "
                         "The weather is sunny today."),
                "max_sentences": 2}}})
        send(proc, {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {
            "name": "make_flashcards", "arguments": {
                "notes": "RAG: Retrieval Augmented Generation\nMCP: Model Context Protocol"}}})
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)
    print("\nDemo finished OK - the server answered every MCP message.")


if __name__ == "__main__":
    main()
