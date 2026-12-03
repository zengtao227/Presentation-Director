"""Register only presentation-director with the existing user-level AI hosts."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import tomllib

NAME = "presentation-director"


def json_mcp(path: Path, entry: dict | None) -> None:
    if entry is None and not path.is_file():
        return
    data = json.loads(path.read_text()) if path.is_file() and path.read_text().strip() else {}
    servers = data.setdefault("mcpServers", {})
    if entry is None:
        if NAME not in servers:
            return
        del servers[NAME]
    else:
        servers[NAME] = entry
    if path.is_file():
        shutil.copyfile(path, path.with_name(path.name + ".bak-presentation-director"))
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def codex_mcp(path: Path, entry: dict | None) -> None:
    raw = path.read_text() if path.is_file() else ""
    original = tomllib.loads(raw)
    if entry is None and NAME not in original.get("mcp_servers", {}):
        return
    keep = []
    skip = False
    for line in raw.splitlines(keepends=True):
        if line.lstrip().startswith("["):
            skip = bool(re.match(r"^\s*\[mcp_servers\.presentation-director(?:\]|\.)", line))
        if not skip:
            keep.append(line)
    output = "".join(keep)
    if entry:
        output += "\n[mcp_servers.presentation-director]\n"
        output += "command = " + json.dumps(entry["command"], ensure_ascii=False) + "\n"
        output += "args = " + json.dumps(entry["args"], ensure_ascii=False) + "\n"
    # Same named-table mechanism as the Windows installer. Parse and refuse
    # unusual TOML shapes rather than silently changing unrelated settings.
    expected = original
    servers = expected.setdefault("mcp_servers", {})
    if entry:
        servers[NAME] = entry
    else:
        servers.pop(NAME, None)
        if not servers and "mcp_servers" not in tomllib.loads(output):
            expected.pop("mcp_servers", None)
    assert tomllib.loads(output) == expected, "Unexpected Codex TOML layout"
    if path.is_file():
        shutil.copyfile(path, path.with_name(path.name + ".bak-presentation-director"))
    path.write_text(output)


def skill(root: Path, source: Path, remove: bool) -> None:
    target = root / "skills" / NAME
    if remove:
        if target.is_dir():
            shutil.rmtree(target)
    else:
        target.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target / "SKILL.md")


def register(home: Path, root: Path, remove: bool) -> None:
    entry = {
        "command": str(root / "python/bin/python"),
        "args": [str(root / "engine/mcp_entrypoint.py")],
    }
    source = root / "engine/host-skill/SKILL.md"
    codex = home / ".codex"
    if codex.is_dir():
        codex_mcp(codex / "config.toml", None if remove else entry)
        skill(codex, source, remove)
        print("Codex:", "removed" if remove else "registered")
    desktop = home / "Library/Application Support/Claude"
    if desktop.is_dir():
        json_mcp(desktop / "claude_desktop_config.json", None if remove else entry)
        print("Claude Desktop:", "removed" if remove else "registered")
    claude = shutil.which("claude")
    if claude is None and (home / ".local/bin/claude").is_file():
        claude = str(home / ".local/bin/claude")
    if claude:
        subprocess.run(
            [claude, "mcp", "remove", "--scope", "user", NAME], capture_output=True, check=False
        )
        if not remove:
            subprocess.run(
                [
                    claude,
                    "mcp",
                    "add",
                    "--scope",
                    "user",
                    NAME,
                    "--",
                    entry["command"],
                    *entry["args"],
                ],
                check=True,
            )
        skill(home / ".claude", source, remove)
        print("Claude Code:", "removed" if remove else "registered")
    if remove:
        skill(home / ".claude", source, True)
        config = home / ".claude.json"
        if config.is_file() and NAME in json.loads(config.read_text()).get("mcpServers", {}):
            if claude:
                raise RuntimeError("Claude Code removal did not complete")
            json_mcp(config, None)
    subprocess.run(
        [
            str(root / "node/bin/node"),
            str(root / "necto-registration.mjs"),
            *(["--remove"] if remove else []),
        ],
        check=True,
    )


if __name__ == "__main__":
    register(Path.home(), Path(__file__).resolve().parent, "--remove" in sys.argv)
