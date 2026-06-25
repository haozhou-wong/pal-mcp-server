# Gemini CLI Setup (Legacy)

PAL no longer ships a Gemini CLI bridge. Gemini CLI integration was removed because the CLI path is no longer reliable for PAL MCP tool invocation.

Use Antigravity CLI (`agy`) for external CLI subagents instead:

```json
{
  "mcpServers": {
    "pal": {
      "command": "/path/to/pal-mcp-server/pal-mcp-server"
    }
  }
}
```

Place that entry in `~/.gemini/config/mcp_config.json`. The setup script writes it automatically when `agy` is installed.

This does not affect Gemini model/API support. `GEMINI_API_KEY`, Gemini model aliases, and the native Gemini provider remain supported.
