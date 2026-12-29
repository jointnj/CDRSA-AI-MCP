import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit, parse_qs
from unittest import TestCase
from unittest.mock import patch
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from desktop_setup import clients, plan, apply
from doubao_link import chat_link, summary
from health_version import VERSION


class HealthTest(TestCase):
    def test_protocol(self):
        with TemporaryDirectory() as t:
            folder = Path(t)
            async def test():
                script = ("import sys,serial,serial.tools.list_ports as ports;"
                          "ports.comports=serial.Serial=lambda *a,**k:sys.exit(7);"
                          "import desktop_server;from pathlib import Path;"
                          "desktop_server.start(Path(sys.argv.pop(1)))")
                params = StdioServerParameters(command=sys.executable, cwd=str(Path(__file__).parent),
                          args=["-B", "-c", script, str(folder), "--check-only"])
                async with stdio_client(params) as streams:
                    async with ClientSession(*streams) as session:
                        await session.initialize()
                        self.assertEqual([t.name for t in (await session.list_tools()).tools], ["cdrsa_health"])
                        result = await session.call_tool("cdrsa_health", {})
                        self.assertFalse(result.isError)
                        data = json.loads(result.content[0].text)
                        event = json.loads((folder / "health.jsonl").read_text())
                        self.assertEqual(data["receipt"],event["receipt"])
                        self.assertEqual(event["hardware_commands"],0)
                        self.assertEqual(event["version"],VERSION)
            asyncio.run(asyncio.wait_for(test(), 30))

    def test_link(self):
        for scheme in ("doubaowork",):
            url = urlsplit(chat_link(scheme, "123456abcdef"))
            self.assertEqual(url.netloc+url.path,"flow/chat/chat_page")
            args = parse_qs(url.query)
            self.assertEqual(set(args),{"input_text","open_new_conversation"})
            message = args["input_text"][0]
            self.assertEqual(message, summary("123456abcdef"))
            self.assertIn("123456abcdef", message)
            self.assertIn("hardware_commands=0", message)
            self.assertNotIn("PowerShell", message)
            self.assertNotIn("LOCALAPPDATA", message)
        with self.assertRaises(ValueError):
            chat_link("https", "123456abcdef")

    def test_desktop_no_receipt_in_url(self):
        self.assertEqual(chat_link("doubao", "123456abcdef"), "https://www.doubao.com/chat/")

    def test_invalid_receipt(self):
        for value in (None, "", "123456abcdef&auto_send_text=x", "123456abcdef\n"):
            with self.assertRaises(ValueError):
                chat_link("doubao", value)

    def test_independent_configs(self):
        with TemporaryDirectory() as tmp, patch.dict("os.environ", {"CODEX_HOME":tmp}):
            root = Path(tmp)
            exe = root / VERSION / "check/CDRSA-AI.exe"
            for c in clients(root,root/"apps",root/"local",lambda x: False):
                if c.mode == "connector":
                    continue
                apply([plan(c,exe)])
                apply([plan(c,exe,check=True)])
                self.assertIsNone(plan(c,exe))
                self.assertIsNone(plan(c,exe,check=True))
                self.assertIn("--check-only", c.path.read_text(encoding="utf8"))
                apply([plan(c,exe,remove=True,check=True)])
                self.assertIsNone(plan(c,exe))
                self.assertNotIn("--check-only", c.path.read_text(encoding="utf8"))
