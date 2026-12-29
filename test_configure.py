import contextlib
import io
import json
from pathlib import Path
import tempfile
import tomllib
import unittest

from configure import CLIENTS, NAME, generate, profile, update


class Profiles(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "中文 user's project"
        self.root.mkdir()
        self.out = self.root / "configs"
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        generate(self.root, "COM19")

    def test_profiles(self):
        for client in CLIENTS:
            data = json.loads((self.out / (client + ".json")).read_text(encoding="utf8"))
            key = {"vscode": "servers", "opencode": "mcp"}.get(client, "mcpServers")
            record = data[key][NAME]
            argv = record["command"] if client == "opencode" else [record["command"], *record["args"]]
            self.assertEqual(argv[0], str(self.root / ".venv/Scripts/python.exe"))
            self.assertEqual(argv[-4:], [str(self.root / "ch347_io_mcp.py"), "--port", "COM19", "--led-test"])
        self.assertEqual((self.out / "trae.json").read_bytes(), (self.root / "trae-mcp.json").read_bytes())
        toml = tomllib.loads((self.out / "codex.toml").read_text(encoding="utf8"))
        self.assertEqual(toml["mcp_servers"], profile("trae", self.root, "COM19")["mcpServers"])
        for client in ("claude-code", "codex"):
            command = (self.out / (client + ".txt")).read_text(encoding="utf8")
            self.assertIn("user''s project", command)
            self.assertIn("'COM19'", command)

    def test_roundtrip(self):
        for client in CLIENTS:
            path = self.root / (client + ".json")
            entry = profile(client, self.root, "COM19")
            original = {next(iter(entry)): {"other": {"command": "example"}}, "other": [1, 2]}
            raw = json.dumps(original).encode("utf-8-sig")
            path.write_bytes(raw)
            update(path, entry)
            self.assertEqual(raw, path.read_bytes())
            update(path, entry, apply=True)
            self.assertEqual(next(self.root.glob(path.name + ".*.bak")).read_bytes(), raw)
            self.assertIn(NAME, json.loads(path.read_bytes())[next(iter(entry))])
            update(path, entry, apply=True)
            self.assertEqual(len(list(self.root.glob(path.name + ".*.bak"))), 1)
            update(path, entry, remove=True, apply=True)
            self.assertEqual(original, json.loads(path.read_bytes()))

    def test_protect_existing(self):
        path = self.root / "settings.json"
        for raw in ['{"x":1,"x":2}', '{"mcpServers":[]}', '{"servers":{}}', '// comment',
                    '{"mcpServers":{"CDRSA_AI":{}}}', '{"mcpServers":{"CDRSA-AI":null}}']:
            path.write_text(raw, encoding="utf8")
            with self.assertRaises(ValueError):
                update(path, profile("cursor", self.root, "COM19"), apply=True)
            self.assertEqual(path.read_text(encoding="utf8"), raw)

    def test_new_file(self):
        path = self.root / "new" / "mcp.json"
        entry = profile("opencode", self.root, "COM19")
        update(path, entry, remove=True, apply=True)
        self.assertFalse(path.exists())
        update(path, entry, apply=True)
        self.assertEqual(json.loads(path.read_bytes()), entry)


if __name__ == "__main__":
    unittest.main()
