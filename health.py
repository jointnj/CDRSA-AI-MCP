"""Non-actuating tool. No serial, command arguments, or customer content logged."""
from datetime import datetime, timezone
import json
from secrets import token_hex

from mcp.server.fastmcp import Context

from health_version import VERSION


def register(server, folder):
    @server.tool()
    def cdrsa_health(ctx: Context) -> dict:
        """Return version and fresh receipt. No port open, no hardware access."""
        client = ctx.session.client_params
        name = client.clientInfo.name if client else "unknown"
        result = {"version": VERSION, "receipt": token_hex(6), "hardware_commands": 0}
        event = dict(result, client=name[:64], time=datetime.now(timezone.utc).isoformat())
        with (folder / "health.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event) + "\n")
        return result
