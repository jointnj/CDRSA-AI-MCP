"""Exercise MCP discovery without enumerating or opening real devices."""
import json
from pathlib import Path
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
STUB = """
import runpy, serial, serial.tools.list_ports, sys, types
def deny(*args, **kwargs):
    raise AssertionError("No serial I/O in offline tests")
serial.Serial.open = deny
serial.tools.list_ports.comports = lambda: [
    types.SimpleNamespace(device=name, vid=0x1A86, pid=0x55DE, serial_number="MOCK")
    for name in ("COM7","COM8")
]
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


async def discover(path):
    params = StdioServerParameters(
        command=sys.executable, cwd=str(ROOT),
        args=["-B", "-X", "utf8", "-c", STUB, "ch347_io_mcp.py",
              "--port", "COM7", "--led-test", "--allowlist", str(path)])
    async with stdio_client(params) as streams:
        async with ClientSession(*streams) as client:
            await client.initialize()
            return [tool.name for tool in (await client.list_tools()).tools]


class Discovery(unittest.TestCase):
    def test_registration(self):
        uart = {"uart_capture", "uart_send"}
        controls = {"control_output", "hold_outputs", "outputs_off", "set_power", "pulse_relay"}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "allow.json"
            for allowed, expected in [([], uart), (["MOCK"], uart | controls)]:
                with self.subTest(allowed=allowed):
                    path.write_text(json.dumps(allowed), encoding="utf-8")
                    tools = asyncio.run(asyncio.wait_for(discover(path), timeout=30))
                    self.assertCountEqual(tools, expected)


if __name__ == "__main__":
    unittest.main()
