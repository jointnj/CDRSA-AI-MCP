"""Installed stdio entry. No shell, no port opened during discovery."""
import json
from pathlib import Path
import sys

from fixture import detect
import ch347_io_mcp as service


def start(directory):
    if sys.argv[1:] == ["--local-health"]:
        from local_health import run
        run()
        return
    import health

    if sys.argv[1:] == ["--check-only"]:
        import anyio
        from mcp.server.fastmcp import FastMCP
        check = FastMCP("CDRSA-AI-Check")
        health.register(check, directory)
        anyio.run(service.desktop_stdio, check)
        return
    health.register(service.mcp, directory)
    binding = json.loads((directory / "board.json").read_text(encoding="utf-8"))
    selected = [b for b in detect(service.detected_boards()) if b.serial == binding["serial"]]
    if len(selected) != 1:
        raise SystemExit("Registered CH347F A/B pair is not connected.")
    board = selected[0]
    control = binding["control"]
    if not isinstance(control, bool):
        raise SystemExit("Invalid control setting")
    sys.argv = ["cdrsa-ai", "--port", board.a, "--uart1", board.b, "--led-test"]
    service.main(bound=(board, control))


if __name__ == "__main__":
    start(Path(sys.executable).parent)
