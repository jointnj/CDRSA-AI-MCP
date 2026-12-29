import io
import json
import tempfile
import unittest
from pathlib import Path

from quick_check import serve


class QuickCheckTest(unittest.TestCase):
    def test_discovery_and_request_validation(self):
        hello = {"protocolVersion": "2025-03-26", "clientInfo": {"name": "test"}}
        calls = [
            ("initialize", hello),
            ("tools/list", {}),
            ("notifications/initialized", {}),
            ("tools/list", {}),
            ("tools/call", {"name": "other"}),
            ("tools/call", {"name": "cdrsa_health", "arguments": {"x": 5}}),
            ("tools/call", {"name": "cdrsa_health", "arguments": {}}),
            ("tools/call", {"name": "cdrsa_health"}),
        ]
        requests = []
        for i, (method, params) in enumerate(calls):
            req = dict(jsonrpc="2.0", method=method, params=params)
            if not method.startswith("notifications/"):
                req["id"] = i
            requests.append(json.dumps(req))
        with tempfile.TemporaryDirectory() as folder:
            out = io.StringIO()
            serve(Path(folder), requests, out)
            responses = [json.loads(line) for line in out.getvalue().splitlines()]
            events = [json.loads(line) for line in (Path(folder) / "health.jsonl").read_text().splitlines()]
        self.assertEqual([r["id"] for r in responses], [0, 1, 3, 4, 5, 6, 7])
        self.assertEqual(responses[0]["result"]["protocolVersion"], hello["protocolVersion"])
        self.assertEqual([t["name"] for t in responses[2]["result"]["tools"]], ["cdrsa_health"])
        for i in (1, 3, 4):
            self.assertIn("error", responses[i])
        self.assertEqual(len(events), 2)
        self.assertNotEqual(events[0]["receipt"], events[1]["receipt"])
        for e, r in zip(events, responses[-2:]):
            self.assertEqual(e["hardware_commands"], 0)
            self.assertEqual(e["receipt"], r["result"]["structuredContent"]["receipt"])
