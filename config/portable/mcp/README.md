# OpenCloning MCP server (bundled)

This folder belongs to the portable UGENE + OpenCloning package. The bundled Python
runtime (`..\..\runtime\python`) already has `opencloning-mcp 0.1.0` installed.

## Start the server

Run `..\..\..\..\启动OpenCloningMCP.bat` (from the portable root), or from this folder:

```
..\..\runtime\python\python.exe -m opencloning_mcp.server
```

Then the MCP endpoint is `http://localhost:8002/mcp` (use `localhost`, not `127.0.0.1`).
The landing page is `http://localhost:8002/`.

Environment variables (optional):

| Variable | Default | Meaning |
|---|---|---|
| `OPENCLONING_MCP_PORT` | `8002` | HTTP port |
| `OPENCLONING_MCP_BASE_URL` | `http://localhost:<port>` | Public URL used in download links |
| `OPENCLONING_MCP_DB_URL` | `sqlite:///opencloning_mcp.sqlite` | Strategy store (SQLite file lives in this folder) |
| `OPENCLONING_MCP_INACTIVITY_MINUTES` | `30` | Delete unused strategies after N minutes |

Strategies are stored in `opencloning_mcp.sqlite` in this folder.

## Configure ZCode (Windows user config)

Easiest: double-click `配置ZCode-MCP.bat` in the portable root, or run:

```
..\..\runtime\python\python.exe register_zcode_mcp.py
```

It merges the following into `%USERPROFILE%\.zcode\cli\config.json` (with a timestamped
backup) and preserves all other settings:

```json
{
  "mcp": {
    "servers": {
      "opencloning": {
        "type": "http",
        "url": "http://localhost:8002/mcp",
        "timeoutMs": 60000
      }
    }
  }
}
```

Restart ZCode and open Settings -> MCP; the `opencloning` server should be connected.
Use `register_zcode_mcp.py --remove` to unregister.

## VS Code

Easy: double-click `配置VSCode-MCP.bat` in the portable root (or run):

```
..\..\runtime\python\python.exe register_vscode_mcp.py
```

It merges `{ "servers": { "opencloning": { "type": "http", "url": "http://localhost:8002/mcp" } } }`
into `%APPDATA%\Code\User\mcp.json` (backup + preserves other servers/inputs). Alternatively use
`code --add-mcp '{"name":"opencloning","type":"http","url":"http://localhost:8002/mcp"}'`, or
copy `mcp-config-vscode.json` to `<project>/.vscode/mcp.json` for a workspace-only entry.
Start `启动OpenCloningMCP.bat` first, reload VS Code, then check `MCP: List Servers`.

## Other clients

- Claude Code: `claude mcp add --transport http -s user opencloning http://localhost:8002/mcp`
- Claude Desktop: `npx mcp-remote http://localhost:8002/mcp`

## Notes

- Official package `opencloning-mcp` is marked proof-of-concept / experimental; its tool
  interface may change.
- The server calls the OpenCloning cloning API in-process (same `opencloning` package as
  the `oc-bridge.exe` CLI). No internet is needed for local operations.
- The server must be running before an MCP client connects; the portable UGENE GUI and
  `vector-design` skill (CLI) work without it.
- See `README.md` in the repo `sources\OpenCloning\python\packages\opencloning-mcp` for the
  complete tool list (import, primers, annotations, Gateway, CRISPR HDR, assemblies, etc.).

> Note: the bundled runtime contains a small local patch in `opencloning_mcp/server.py`
> (allowed_hosts/allowed_origins for localhost) because mcp 2.3.x/2.4.x defaults reject
> `/mcp` with HTTP 421 `Invalid Host header`; keep this patch if you upgrade opencloning-mcp.
