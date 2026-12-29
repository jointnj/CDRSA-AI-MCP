"""Generate local stdio configurations. Never opens the fixture."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import time

ROOT = Path(__file__).resolve().parent
NAME = "CDRSA-AI"
CLIENTS = ("trae", "cursor", "claude-desktop", "cline", "gemini", "vscode", "opencode")


def profile(client, root, port):
    exe = str(root / ".venv/Scripts/python.exe")
    args = ["-B", "-X", "utf8", str(root / "ch347_io_mcp.py"), "--port", port, "--led-test"]
    item = {"command": exe, "args": args}
    if client == "vscode":
        return {"servers": {NAME: {"type": "stdio", **item}}}
    if client == "opencode":
        return {"mcp": {NAME: {"type": "local", "command": [exe, *args]}}}
    return {"mcpServers": {NAME: item}}


def render(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def generate(root, port):
    out = root / "configs"
    out.mkdir(exist_ok=True)
    for client in CLIENTS:
        value = render(profile(client, root, port))
        (out / (client + ".json")).write_text(value, encoding="utf-8")
        if client == "trae":
            (root / "trae-mcp.json").write_text(value, encoding="utf-8")
    spec = profile("trae", root, port)["mcpServers"][NAME]
    toml = (f"[mcp_servers.{NAME}]\ncommand = {json.dumps(spec['command'], ensure_ascii=False)}\n"
            f"args = {json.dumps(spec['args'], ensure_ascii=False)}\n")
    (out / "codex.toml").write_text(toml, encoding="utf-8")
    argv = [spec["command"], *spec["args"]]
    quoted = " ".join("'" + x.replace("'", "''") + "'" for x in argv)
    for client, cmd in (("codex", "codex mcp add"),
                        ("claude-code", "claude mcp add --transport stdio --scope user")):
        (out / (client + ".txt")).write_text(f"{cmd} {NAME} -- {quoted}\n", encoding="utf-8")
    print("Generated local profiles in", out)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key; merge manually")
        result[key] = value
    return result


def update(path, profile_data, remove=False, apply=False):
    if path.is_symlink() or path.suffix.lower() != ".json":
        raise ValueError("Choose a regular .json configuration file")
    original = path.read_bytes() if path.exists() else None
    data = {} if original is None else json.loads(original.decode("utf-8-sig"), object_pairs_hook=unique)
    key, entries = next(iter(profile_data.items()))
    if not isinstance(data, dict) or not isinstance(data.get(key, {}), dict):
        raise ValueError("Unexpected JSON structure")
    if key not in data and any(k in data for k in ("servers", "mcpServers", "mcp")):
        raise ValueError("Different MCP schema; check the selected client")
    servers = data.setdefault(key, {})
    for name, entry in servers.items():
        if name.casefold().replace("_", "-") == NAME.casefold():
            if name != NAME or entry != entries[NAME]:
                raise ValueError("Existing CDRSA-AI differs; inspect it manually")
    if (NAME in servers) != remove:
        print("Already in requested state")
        return
    if remove:
        del servers[NAME]
    else:
        servers.update(entries)
    payload = render(data).encode("utf-8")
    print("Remove" if remove else "Add", NAME, path)
    if not apply:
        print("Preview only. Use --apply to write.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(payload)
        if original is not None:
            backup = path.with_name(path.name + f".cdrsa-{time.time_ns()}.bak")
            with backup.open("xb") as b:
                b.write(original)
            print("Backup:", backup)
            shutil.copymode(path, tmp)
            if path.read_bytes() != original:
                raise ValueError("File changed while editing; stopped")
            os.replace(tmp, path)
        else:
            os.link(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", nargs="?", type=str.upper)
    parser.add_argument("--client", choices=CLIENTS)
    parser.add_argument("--file", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--remove", action="store_true")
    parser.add_argument("--ports", action="store_true")
    args = parser.parse_args()
    if args.ports:
        from serial.tools.list_ports import comports
        for item in comports():
            if (item.vid, item.pid) == (0x1A86, 0x55DE):
                print(item.device, item.description, item.serial_number)
        return
    if not (ROOT / ".venv/Scripts/python.exe").is_file():
        parser.error("Run install.cmd first")
    if args.client or args.file or args.remove or args.apply:
        if not args.client or not args.file:
            parser.error("Specify --client and --file together")
        if args.port:
            parser.error("Change the port via install.cmd before merging")
        saved = json.loads((ROOT / "trae-mcp.json").read_text(encoding="utf-8"))
        argv = saved["mcpServers"][NAME]["args"]
        port = argv[argv.index("--port") + 1]
        if not re.fullmatch(r"COM[1-9][0-9]*", port):
            parser.error("Invalid saved COM port")
        update(args.file.expanduser(), profile(args.client, ROOT, port), args.remove, args.apply)
    else:
        port = args.port or "COM7"
        if not re.fullmatch(r"COM[1-9][0-9]*", port):
            parser.error("Expected COM number, e.g. COM7")
        generate(ROOT, port)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        raise SystemExit(f"Configuration stopped: {exc}") from None
