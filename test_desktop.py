import json
import os
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from desktop_setup import Client, clients, apply, plan, deployment, snapshot
from fixture import Board, detect


def port(n, label, sn="mock"):
    return SimpleNamespace(vid=0x1a86, pid=0x55de, serial_number=sn,
                           device=f"COM{n}", description=f"USB-HiSpeed-SERIAL-{label} CH347F")


class Installer(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())) / "安装 test"
        self.root.mkdir()
        self.bin = self.root / "test.exe"
        self.bin.write_bytes(b"test")
        self.exe, self.files = deployment(self.root, Board("mock","COM7","COM6"), False, self.bin)

    def test_port(self):
        pair = [port(6, "B"), port(7, "A")]
        self.assertEqual(detect(pair), [Board("mock", "COM7", "COM6")])
        for other in [port(5,"B","other"), port(3,"A"), port(2,"?")]:
            self.assertFalse(detect([pair[1], other]))
        self.assertFalse(detect(pair + [port(8,"A")]))

    def test_clients(self):
        with patch.dict(os.environ, {"CODEX_HOME":str(self.root/"codex")}):
            targets = clients(self.root, self.root/"roaming", self.root/"local", lambda x: False)
        self.assertFalse(any(c.found for c in targets))
        self.assertEqual(len(targets),16)
        apply([(p, None, v) for p,v in self.files.items()])
        for c in targets:
            if c.mode == "connector":
                continue
            with self.subTest(client=c.title):
                apply([plan(c,self.exe)])
                self.assertIsNone(plan(c,self.exe))
                content = c.path.read_text(encoding="utf8")
                doc = tomllib.loads(content) if c.mode=="toml" else json.loads(content)
                self.assertIn("CDRSA-AI", next(iter(doc.values())))
                apply([plan(c,self.exe,remove=True)])
                self.assertIsNone(plan(c,self.exe,remove=True))

    def test_conflict(self):
        c = Client("Codex", self.root/"config.toml", True, "toml")
        raw = b'# keep\n[mcp_servers.CDRSA_AI]\ncommand="original"\n[mcp_servers.other]\ncommand="else"\n'
        c.path.write_bytes(raw)
        with self.assertRaises(ValueError):
            plan(c,self.exe)
        with self.assertRaises(ValueError):
            plan(c,self.exe,remove=True)
        backups = apply([plan(c,self.exe,replace=True)])
        self.assertEqual(backups[0].read_bytes(), raw)
        self.assertIn("# keep", c.path.read_text(encoding="utf8"))
        self.assertIn("other",tomllib.loads(c.path.read_text(encoding="utf8"))["mcp_servers"])

    def test_rollback(self):
        first, second = self.root/"first", self.root/"second"
        first.write_bytes(b"before")
        second.write_bytes(b"other")
        with self.assertRaises(ValueError):
            apply([(first,b"before",b"after"),(second,None,b"refuse")])
        self.assertEqual(snapshot(first),b"before")
        self.assertEqual(snapshot(second),b"other")

    def test_malformed(self):
        c = Client("WorkBuddy", self.root/"mcp.json", True)
        c.path.write_text('{"mcpServers":{},"mcpServers":{}}')
        with self.assertRaises(ValueError):
            plan(c,self.exe)


if __name__ == "__main__":
    unittest.main()
