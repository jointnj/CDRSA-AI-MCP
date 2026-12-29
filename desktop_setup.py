"""Local Windows MCP setup. No access to serial lines or client credentials."""
from dataclasses import dataclass
from pathlib import Path
import json
import os
import hashlib
import shutil
import tempfile
import time
import tomllib
import tomlkit

from configure import unique, render, NAME

from health_version import VERSION


@dataclass(frozen=True)
class Client:
    title: str
    path: Path
    found: bool
    mode: str = "json"


def clients(home, roaming, local, which=shutil.which):
    result = []

    def add(title, path, *signals, mode="json"):
        found = path.is_file() or any(which(x) if isinstance(x, str) else x.exists() for x in signals)
        result.append(Client(title, path, bool(found), mode))

    def app(name):
        return local / "Programs" / name

    for folder in ("Trae CN", "TRAE SOLO CN", "Trae", "TRAE SOLO"):
        add(folder, roaming / folder / "User/mcp.json", roaming / folder, app(folder))
    add("WorkBuddy", home / ".workbuddy/mcp.json", home / ".workbuddy", roaming / "WorkBuddy")
    add("豆包 · 本地自检", local / "CDRSA-AI/Doubao" / VERSION / "CDRSA-AI.exe",
        roaming / "Doubao", local / "Doubao", home / "Doubao", mode="connector")
    add("通义 Qwen Code", home / ".qwen/settings.json", home / ".qwen", "qwen")
    add("Kimi Code CLI", home / ".kimi/mcp.json", home / ".kimi", "kimi")
    codex = Path(os.getenv("CODEX_HOME") or home / ".codex")
    add("Codex", codex / "config.toml", roaming / "Codex", "codex", mode="toml")
    add("Claude Desktop", roaming / "Claude/claude_desktop_config.json", roaming / "Claude")
    add("Claude Code", home / ".claude.json", home / ".claude", "claude")
    add("Cursor", home / ".cursor/mcp.json", home / ".cursor", roaming / "Cursor", "cursor")
    add("VS Code · Copilot", roaming / "Code/User/mcp.json", roaming / "Code", "code", mode="vs")
    add("Cline · VS Code", roaming / "Code/User/globalStorage/saoudrizwan.claude-dev/settings/cline_mcp_settings.json",
        roaming / "Code/User/globalStorage/saoudrizwan.claude-dev")
    add("Gemini CLI", home / ".gemini/settings.json", home / ".gemini", "gemini")
    add("OpenCode", home / ".config/opencode/opencode.json", home / ".config/opencode", "opencode", mode="oc")
    return sorted(result, key=lambda a: not a.found)


def deployment(base, board, control, source):
    data = render({"serial": board.serial, "control": control}).encode()
    body = source.read_bytes()
    ident = hashlib.sha256(data + body).hexdigest()[:20]
    folder = base / VERSION / ident
    return folder / "CDRSA-AI.exe", {folder / "board.json": data, folder / "CDRSA-AI.exe": body}


def config(client, exe):
    rec = {"command": str(exe), "args": []}
    if client.mode == "vs":
        return "servers", {"type": "stdio", **rec}
    if client.mode == "oc":
        return "mcp", {"type": "local", "command": [str(exe)]}
    if client.mode == "toml":
        return "mcp_servers", rec
    return "mcpServers", rec


def snapshot(path):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"请检查文件路径 {path}")
    return path.read_bytes() if path.exists() else None


def plan(client, exe, remove=False, replace=False, check=False):
    path = client.path
    raw = snapshot(path)
    toml = client.mode == "toml"
    key, entry = config(client, exe)
    server_name = NAME + "-Check" if check else NAME
    if check:
        if client.mode == "oc":
            entry["command"].append("--check-only")
        else:
            entry["args"] = ["--check-only"]
    text = raw.decode("utf-8-sig") if raw is not None else ("" if toml else "{}")
    try:
        if toml:
            tomllib.loads(text)
            doc = tomlkit.parse(text)
        else:
            doc = json.loads(text, object_pairs_hook=unique)
    except Exception:
        raise ValueError(f"{client.title} 配置无法无损解析，保留原文件") from None
    if (not isinstance(doc, dict) or not isinstance(doc.get(key, {}), dict) or
            (not toml and key not in doc and any(k in doc for k in ("mcpServers", "servers", "mcp")))):
        raise ValueError(f"{client.title} 配置结构不符")
    items = doc.get(key, {})
    names = [k for k in items if k.casefold().replace("_", "-") == server_name.casefold()]
    if len(names) > 1:
        raise ValueError(f"{client.title} 有多个同名服务")
    name = names[0] if names else server_name
    if remove:
        if not names:
            return None
        current = items[name]
        cmd = current.get("command") if isinstance(current, dict) else None
        if isinstance(cmd, list) and cmd:
            cmd = cmd[0]
        if not isinstance(cmd, str) or Path(cmd).name != "CDRSA-AI.exe" or not Path(cmd).is_relative_to(exe.parents[2]):
            raise ValueError(f"{client.title} 旧服务不属于本安装器，已保留")
        del items[name]
        if toml and not items:
            del doc[key]
    else:
        if names and items[name] == entry:
            return None
        if names and not replace:
            raise ValueError(f"{client.title} 已有不同的 CDRSA-AI 配置。可勾选替换同名服务。")
        if key not in doc:
            doc[key] = {}
        doc[key][name] = entry
    if toml:
        output = tomlkit.dumps(doc)
        if tomllib.loads(output) != doc.unwrap():
            raise ValueError("TOML 校验未通过")
    else:
        output = render(doc)
    return path, raw, output.encode("utf-8")


def put(path, previous, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        tmp.write_bytes(content)
        if snapshot(path) != previous:
            raise ValueError(f"文件已被其他程序更改 {path}")
        if previous is None:
            os.link(tmp, path)
        else:
            shutil.copymode(path, tmp)
            os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def apply(changes):
    work = [c for c in changes if c is not None]
    if len({c[0] for c in work}) != len(work):
        raise ValueError("多个客户端指向同一文件")
    done = []
    backups = []
    try:
        for path, raw, new in work:
            if raw is not None:
                backup = path.with_name(path.name + f".cdrsa-{time.time_ns()}.bak")
                with backup.open("xb") as f:
                    f.write(raw)
                backups.append(backup)
            put(path, raw, new)
            done.append((path, raw, new))
    except Exception as err:
        failed = []
        for path, raw, new in reversed(done):
            try:
                if raw is None and snapshot(path) == new:
                    path.unlink()
                else:
                    if raw is None:
                        raise ValueError("modified")
                    put(path, new, raw)
            except Exception:
                failed.append(str(path))
        if failed:
            raise RuntimeError("需检查回滚文件\n" + "\n".join(failed)) from err
        raise
    return backups


def check_path(base, payload):
    suffix = hashlib.sha256(payload.read_bytes()).hexdigest()[:12]
    return base / VERSION / ("check-" + suffix) / "CDRSA-AI.exe"
