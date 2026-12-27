# Beginner MCP Server 🔌

A small, working **MCP (Model Context Protocol)** server in pure Python —
no API key, no extra packages to install.

## What is MCP? (simple English)

AI apps need tools: a calculator, a database, your files, a search engine.
Before MCP, every AI app needed its own special plug for every tool.

**MCP is one standard plug for all of them** — like USB for AI.
You build one MCP server, and many AI apps (Claude, Cursor, Copilot,
LangGraph agents, and more) can discover and use your tools.

## Why is it trending?

MCP is now supported by almost every big AI agent framework and AI app.
Companies are hiring people who can build MCP servers and connect AI
agents to real tools and real data. Learning MCP is a strong GenAI skill.

## The 3 tools in this server

| Tool | What it does | Example |
|---|---|---|
| `calculator` | Safely calculates maths (never runs arbitrary code) | `(12 + 8) * 3` → `60` |
| `summarize_text` | Picks the most important sentences from a paragraph | 4 sentences → best 2 |
| `make_flashcards` | Turns `Term: definition` lines into study flashcards | `RAG: Retrieval Augmented Generation` → a Q/A card |

## How to run it

You need only Python 3. Nothing to install.

```bash
# 1. See it work (demo client talks to the server like a real AI app)
python3 demo_client.py

# 2. Run the tests
python3 test_server.py

# 3. Run the server itself (waits for MCP messages on stdin)
python3 server.py
```

## How MCP works here

The server speaks **JSON-RPC 2.0 over stdio** — one JSON message per line,
the same way a real MCP client talks to a local server:

1. Client sends `initialize` → server replies with its name and version.
2. Client sends `tools/list` → server lists its 3 tools and their inputs.
3. Client sends `tools/call` → server runs the tool and returns the result.

Try sending this one line to `python3 server.py`:

```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "calculator", "arguments": {"expression": "7 * 6"}}}
```

You get back:

```json
{"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "7 * 6 = 42"}], "isError": false}}
```

## Connect it to a real AI app

Any MCP client that supports local (stdio) servers can run it with:

```json
{
  "mcpServers": {
    "beginner-mcp-server": {
      "command": "python3",
      "args": ["/full/path/to/beginner-mcp-server/server.py"]
    }
  }
}
```

## What I learned

- MCP handshake: `initialize` → `notifications/initialized`
- Tool discovery with `tools/list` and JSON Schemas for tool inputs
- Tool calling with `tools/call`, and reporting tool errors without crashing
- Safe expression evaluation with Python's `ast` module (no `eval`)

## Next steps

- [ ] Add a tool that searches my own notes folder
- [ ] Add MCP **resources** and **prompts** (the other two MCP features)
- [ ] Rebuild this with the official `mcp` Python SDK
- [ ] Connect it to an LLM agent so the AI chooses the tool itself

---

Built by [Pavanakumarc](https://github.com/Pavanakumarc) while learning Generative AI.
Part of a daily series of small, working AI projects.
