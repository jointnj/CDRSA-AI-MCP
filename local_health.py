"""Run a single, self-check-only stdio session without any serial tool."""
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import Implementation
from health_version import VERSION


async def verify():
    params = StdioServerParameters(command=sys.executable, args=["--check-only"])
    identity = Implementation(name="CDRSA-local-check", version=VERSION)
    async with stdio_client(params) as streams:
        async with ClientSession(*streams, client_info=identity) as client:
            await client.initialize()
            tools = await client.list_tools()
            if [t.name for t in tools.tools] != ["cdrsa_health"]:
                raise RuntimeError("Unexpected tool list")
            result = await client.call_tool("cdrsa_health", {})
            data = result.structuredContent
            if data is None and len(result.content) == 1 and result.content[0].type == "text":
                data = json.loads(result.content[0].text)
            if (result.isError or not data or data.get("version") != VERSION or
                    data.get("hardware_commands") != 0 or not data.get("receipt")):
                raise RuntimeError("Invalid diagnostic result")
            return data


def run():
    print(json.dumps(asyncio.run(asyncio.wait_for(verify(), timeout=25))))
