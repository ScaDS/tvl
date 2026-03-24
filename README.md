# TVL Brutto MCP Server

An MCP (Model Context Protocol) server to compute personnel costs according to TV-L.

Note: This is unfinished research software. Additional detailed testing is required before production use.

## Installation

1. Clone this repository:
```bash
git clone https://github.com/scads/tvl-mcp.git
cd tvl-mcp
```

2. Install dependencies using uv:
```bash
uv sync
```

## Running the Server

Start the MCP server using uv:

```bash
uv run tvl-mcp
```

The server will run and listen for MCP client connections via stdio.

## MCP Client Configuration

To use this server with an MCP client (like Claude Desktop), add the following configuration:

Add to your Claude Desktop config file (typically at `%APPDATA%\Claude\claude_desktop_config.json` on Windows):

```json
{
  "mcpServers": {
    "tvl-assistant": {
      "command": "uv",
      "args": [
        "--directory",
        "C:\\path\\to\\tvl-mcp",
        "run",
        "tvl-mcp"
      ]
    }
  }
}
```

Replace `C:\\path\\to\\tvl-mcp` with the actual path to this repository on your system.

## Usage

Example prompt:

```
What would a E13 level 4 engineer cost for the six months from july to december 2026 according to TV-L?
```

## Development

The project uses:
- `mcp` for the Model Context Protocol server implementation
- `pywin32` for Windows COM automation to interact with Outlook
- `uv` for dependency management and running

## Troubleshooting

## License

This project is open source and available under the MIT License.
