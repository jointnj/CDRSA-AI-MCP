"""Small stdio-only MCP responder for clients that snapshot tools at startup."""
from datetime import datetime, timezone
import json
from pathlib import Path
from secrets import token_hex
import sys

from health_version import VERSION

TOOL = {"name": "cdrsa_health",
        "description": "CDRSA-AI connection health check. Return version and fresh receipt without hardware access.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}}
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")


def serve(folder, incoming, outgoing):
    name = None
    ready = False
    for line in incoming:
        msg = None
        try:
            msg = json.loads(line)
            if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
                raise ValueError
            method = msg["method"]
            params = msg.get("params", {})
            if "id" not in msg:
                if method == "notifications/initialized" and name is not None:
                    ready = True
                continue
            reply = {"jsonrpc": "2.0", "id": msg["id"]}
            if method == "ping":
                reply["result"] = {}
            elif method == "initialize" and name is None:
                requested = params["protocolVersion"]
                name = str(params["clientInfo"]["name"])[:64]
                reply["result"] = {
                    "protocolVersion": requested if requested in VERSIONS else VERSIONS[0],
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "CDRSA-AI-Check", "version": VERSION}}
            elif ready and method == "tools/list":
                reply["result"] = {"tools": [TOOL]}
            elif ready and method == "tools/call":
                if params.get("name") != TOOL["name"] or params.get("arguments", {}) != {}:
                    raise ValueError
                result = {"version": VERSION, "receipt": token_hex(6), "hardware_commands": 0}
                event = dict(result, client=name, time=datetime.now(timezone.utc).isoformat())
                with (folder / "health.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(event) + "\n")
                reply["result"] = {"content": [{"type": "text", "text": json.dumps(result)}],
                                   "structuredContent": result, "isError": False}
            else:
                reply["error"] = {"code": -32601, "message": "Method not available"}
        except (ValueError, KeyError, AttributeError, TypeError, OSError) as exc:
            reply = {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None,
                     "error": {"code": -32603 if isinstance(exc, OSError)
                               else -32602, "message": "Self-check failed"}}
        print(json.dumps(reply), file=outgoing, flush=True)


if __name__ == "__main__":
    if sys.argv[1:] != ["--check-only"]:
        raise SystemExit(2)
    sys.stdin.reconfigure(encoding="utf-8")
    serve(Path(sys.executable if getattr(sys, "frozen", False) else __file__).parent,
          sys.stdin, sys.stdout)
