import json, re, sys
from pathlib import Path
root = Path(__file__).resolve().parent
port = sys.argv[1].upper() if len(sys.argv)>1 else "COM7"
if not re.fullmatch(r"COM[1-9][0-9]*",port):
    raise SystemExit("Expected COM number, e.g. COM7")
python = root / ".venv/Scripts/python.exe"
if not python.is_file():
    raise SystemExit("Run install.cmd first")
config = {"mcpServers":{"CDRSA-AI":{"command":str(python),"args":[str(root/"ch347_io_mcp.py"),"--port",port,"--led-test"]}}}
(root/"trae-mcp.json").write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding="utf-8")
