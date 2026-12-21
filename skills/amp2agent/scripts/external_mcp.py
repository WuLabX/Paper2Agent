# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Serve or verify one aggregate evaluation via real MCP stdio."""

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from evidence import canonical, digest, read_report, require
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP


def serve(path):
    app = FastMCP("Amp2Agent-report")

    @app.tool()
    def read_evaluation(run_id: str) -> dict[str, object]:
        """Read this server's fixed, aggregate evaluation by run ID."""
        data = read_report(path)
        require(run_id == data["run_id"], "unknown run")
        return data

    app.run(transport="stdio")


async def collect(path, command=None):
    sha = digest(path.read_bytes())
    expected = read_report(path)
    argv = command or [
        sys.executable,
        str(Path(__file__).resolve()),
        "serve",
        str(path),
    ]
    params = StdioServerParameters(command=argv[0], args=argv[1:])
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        info = await client.initialize()
        inventory = (await client.list_tools()).tools
        method = "read_evaluation"
        require(any(t.name == method for t in inventory), "missing read_evaluation")
        args = {"run_id": expected["run_id"]}
        response = await client.call_tool(method, args)
        require(not response.isError, "external call failed")
        result = response.structuredContent
        require(
            canonical(result) == canonical(expected),
            "external result differs from raw report",
        )
        require(digest(path.read_bytes()) == sha, "report changed during call")
        return {
            "method": method,
            "server": info.serverInfo.name,
            "mode": "replay"
            if info.serverInfo.name == "Amp2Agent-report"
            else "external",
            "called_at": datetime.now(UTC).isoformat(),
            "raw": path.name,
            "sha256": sha,
            "response": result,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["serve", "collect"])
    parser.add_argument("report", type=Path)
    parser.add_argument(
        "--server", nargs=argparse.REMAINDER, help="trusted server command and args"
    )
    args = parser.parse_args()
    if args.server == [] or (args.action == "serve" and args.server):
        parser.error("--server requires collect and a command")
    path = args.report.resolve()
    if args.action == "serve":
        serve(path)
    else:
        receipt = asyncio.run(asyncio.wait_for(collect(path, args.server), timeout=60))
        output = path.with_suffix(".receipt.json")
        with output.open("x", encoding="utf-8") as f:
            json.dump(receipt, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
        print(output)


if __name__ == "__main__":
    main()
