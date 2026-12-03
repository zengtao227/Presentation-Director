"""Phase 5 packaging regressions. Fixture homes never touch the owner's hosts."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

tomllib = pytest.importorskip("tomllib")

ROOT = Path(__file__).resolve().parents[1]
PACKAGING = ROOT / "packaging"


def load_hosts():
    spec = importlib.util.spec_from_file_location(
        "pd_register_hosts", PACKAGING / "macos/register-hosts.py"
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_macos_host_registration_upgrade_and_remove(tmp_path, monkeypatch):
    hosts = load_hosts()
    home = tmp_path / "home"
    root = home / "Library/Application Support/PresentationDirector"
    source = root / "engine/host-skill/SKILL.md"
    source.parent.mkdir(parents=True)
    source.write_text("v1")
    codex = home / ".codex/config.toml"
    codex.parent.mkdir()
    codex.write_text('model = "existing"\n[mcp_servers.other]\ncommand = "keep"\n')
    claude = home / "Library/Application Support/Claude/claude_desktop_config.json"
    claude.parent.mkdir(parents=True)
    original = {"mcpServers": {"other": {"command": "keep"}}, "preferences": {"keep": True}}
    claude.write_text(json.dumps(original))
    monkeypatch.setattr(hosts.shutil, "which", lambda _: None)
    calls = []
    monkeypatch.setattr(hosts.subprocess, "run", lambda args, **kwargs: calls.append(args))
    hosts.register(home, root, False)
    entry = {
        "command": str(root / "python/bin/python"),
        "args": [str(root / "engine/mcp_entrypoint.py")],
    }
    assert tomllib.loads(codex.read_text())["mcp_servers"] == {
        "other": {"command": "keep"},
        hosts.NAME: entry,
    }
    assert json.loads(claude.read_text())["mcpServers"][hosts.NAME] == entry
    source.write_text("v2")
    hosts.register(home, root, False)
    assert (home / ".codex/skills/presentation-director/SKILL.md").read_text() == "v2"
    assert list(tomllib.loads(codex.read_text())["mcp_servers"]).count(hosts.NAME) == 1
    hosts.register(home, root, True)
    hosts.register(home, root, True)
    assert tomllib.loads(codex.read_text()) == {
        "model": "existing",
        "mcp_servers": {"other": {"command": "keep"}},
    }
    assert json.loads(claude.read_text()) == original
    assert not (home / ".codex/skills/presentation-director").exists()
    assert calls[-1][-1] == "--remove"


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS shell installer")
def test_macos_setup_upgrade_uninstall_preserves_decks(tmp_path):
    # Actual Setup/Uninstall scripts; a stub runtime isolates file lifecycle from Office.
    home = tmp_path / "home"
    user_deck = home / "Documents/Presentation Director/Decks/user.pptx"
    user_deck.parent.mkdir(parents=True)
    user_deck.write_bytes(b"user-deck")
    other_config = home / ".config/necto/application-mcp.json"
    other_config.parent.mkdir(parents=True)
    other_config.write_bytes(b"unchanged")
    package = tmp_path / "package"
    files = package / "files"
    binary = files / "python/bin/python"
    binary.parent.mkdir(parents=True)
    # The only executable in the package is a fixture; no real host registrations are invoked.
    binary.write_text(  # shell fixture
        '#!/bin/bash\ncase "$1" in\n-m) printf \'{"passed": true}\\n\';;\n-c) exit 0;;\n*) printf "register %s\\n" "$*";;\nesac\n'  # noqa: E501
    )
    binary.chmod(0o755)
    node = files / "node/bin/node"
    node.parent.mkdir(parents=True)
    node.write_text("#!/bin/bash\nexit 0\n")
    node.chmod(0o755)
    for name in ("Setup.command", "Uninstall.command"):
        shutil.copy2(PACKAGING / "macos" / name, package / name)
    shutil.copy2(package / "Uninstall.command", files / "Uninstall.command")
    (files / "register-hosts.py").touch()
    (files / "old-only").write_text("old")
    (files / "version").write_text("v1")
    env = {**os.environ, "HOME": str(home)}
    dest = home / "Library/Application Support/PresentationDirector"

    def run(script):
        return subprocess.run(
            ["/bin/bash", str(script)], env=env, check=True, capture_output=True, text=True
        )

    run(package / "Setup.command")
    assert (dest / "version").read_text() == "v1"
    assert (dest.stat().st_mode & 0o077) == 0
    original_stat = (files / "version").stat()
    (files / "version").write_text("v2")
    # Same length and exact timestamp: rsync's default quick check missed this.
    os.utime(files / "version", ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
    (files / "old-only").unlink()
    run(package / "Setup.command")
    assert (dest / "version").read_text() == "v2"
    assert not (dest / "old-only").exists()
    assert user_deck.read_bytes() == b"user-deck"
    assert other_config.read_bytes() == b"unchanged"
    run(dest / "Uninstall.command")
    run(package / "Uninstall.command")
    assert not dest.exists()
    assert user_deck.read_bytes() == b"user-deck"
    assert other_config.read_bytes() == b"unchanged"


@pytest.mark.skipif(
    shutil.which("node") is None, reason="Node required for Necto registration fixture"
)
def test_necto_registration_preserves_other_entries_and_refuses_conflict(tmp_path):
    script = tmp_path / "check.mjs"
    script.write_text("""
import assert from 'node:assert/strict';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import path from 'node:path';
const {updateRegistration} = await import(process.argv[2]);
const configRoot = process.argv[3];
await mkdir(configRoot, {mode: 0o700});
const file = path.join(configRoot, 'application-mcp.json');
const context = {configRoot};
let locked = false;
const locks = {withInstanceLifecycleLock: async (ctx, callback) => {
  assert.equal(ctx, context); assert(!locked); locked = true;
  try { return await callback(); } finally { locked = false; }
}};
const worker = {loadApplicationConfig: async () => {
  assert(locked);
  try { return JSON.parse(await readFile(file, 'utf8')); }
  catch(e) { if(e.code === 'ENOENT') e.code = 'APPLICATION_CONFIG_UNAVAILABLE'; throw e; }
}, safeExecutable: async () => assert(locked)};
const core = {context, worker, locks};
const entry = {command: '/product/python', args: ['/product/engine/mcp_entrypoint.py']};
const other = {command: '/other', args: []};
assert(await updateRegistration(core, entry));
await writeFile(file, JSON.stringify({servers: {'presentation-director': entry, other}}),
  {mode: 0o600});
const before = await readFile(file, 'utf8');
assert.equal(await updateRegistration(core, entry), false);
assert.equal(await readFile(file, 'utf8'), before);
await assert.rejects(updateRegistration(core, {...entry, command:'/conflict'}),
  /NECTO_SERVER_NAME_CONFLICT/);
await assert.rejects(updateRegistration(core, {...entry, command:'/conflict'}, true),
  /NECTO_SERVER_NAME_CONFLICT/);
assert.equal(await readFile(file, 'utf8'), before);
assert(await updateRegistration(core, entry, true));
assert.deepEqual(JSON.parse(await readFile(file, 'utf8')), {servers:{other}});
assert.equal(await updateRegistration(core, entry, true), false);
""")
    subprocess.run(
        [
            shutil.which("node"),
            str(script),
            (PACKAGING / "necto-registration.mjs").as_uri(),
            str(tmp_path / "config"),
        ],
        check=True,
    )


def test_windows_installer_reuses_engine_renderer_and_retains_uninstall_entry():
    install = (PACKAGING / "windows/install.ps1").read_text(encoding="utf-8-sig")
    build = (PACKAGING / "windows/build.sh").read_text()
    assert "from engine.render_check import find_pptx_renderer" in install
    assert "KWPP.Application" not in install
    assert '"$HERE/uninstall.ps1" "$HERE/Uninstall.cmd" "$FILES/"' in build
    assert install.index("robocopy $Src $Dest /MIR") < install.index("engine.cli selftest")
    assert "重新运行以前可用的 ZIP" in install


@pytest.mark.skipif(
    sys.platform != "darwin" or shutil.which("pwsh") is None,
    reason="macOS PowerShell fixture; HP actual Windows verification is separate",
)
def test_windows_powershell_lifecycle_fixture(tmp_path):
    # Actual PS scripts with isolated paths and simulated Windows executables/robocopy.
    home = tmp_path / "user"
    appdata = home / "AppData/Roaming"
    local = home / "AppData/Local"
    temp = tmp_path / "temp"
    for path in (appdata, local, temp):
        path.mkdir(parents=True)
    data = home / "Documents/Presentation Director/Decks/user.pptx"
    data.parent.mkdir(parents=True)
    data.write_bytes(b"keep user deck")
    config = home / ".config/necto/application-mcp.json"
    config.parent.mkdir(parents=True)
    config.write_bytes(b"keep Necto config")
    other = {"mcpServers": {"other": {"command": "keep"}}}
    wb = home / ".workbuddy/mcp.json"
    desktop = appdata / "Claude/claude_desktop_config.json"
    for p in (wb, desktop):
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps(other))
    codex = home / ".codex/config.toml"
    codex.parent.mkdir()
    codex.write_text('[mcp_servers.other]\ncommand = "keep"\n')
    package = tmp_path / "package"
    files = package / "files"
    binary = files / "python/python.exe"
    binary.parent.mkdir(parents=True)
    binary.write_text(
        '#!/bin/bash\nif [ "$1" = -c ]; then printf \'["wps", "WPS"]\\n\'; '
        'else printf \'{"passed": true, "pages": 6, "renderer": "WPS"}\\n\'; fi\n'
    )
    binary.chmod(0o755)
    node = files / "node/node.exe"
    node.parent.mkdir()
    node.write_text("#!/bin/bash\nexit 0\n")
    node.chmod(0o755)
    skill_file = files / "engine/host-skill/SKILL.md"
    skill_file.parent.mkdir(parents=True)
    skill_file.write_text("v1")
    (files / "old-only").touch()
    shutil.copy2(PACKAGING / "windows/install.ps1", package / "install.ps1")
    shutil.copy2(PACKAGING / "windows/uninstall.ps1", files / "uninstall.ps1")
    shutil.copy2(PACKAGING / "windows/Uninstall.cmd", files / "Uninstall.cmd")
    harness = tmp_path / "invoke.ps1"
    harness.write_text("""
param([string]$Target,[switch]$Install)
function global:robocopy($Src,$Dest) {
    Get-ChildItem -LiteralPath $Dest -Force | Remove-Item -Recurse -Force
    Copy-Item (Join-Path $Src '*') $Dest -Recurse -Force
    $global:LASTEXITCODE = 1
}
function global:Get-Command { param($Name,$ErrorAction) }
function global:Get-Process { param($Name,$ErrorAction) }
if ($Install) { & $Target -Quiet } else { & $Target }
""")
    env = {
        **os.environ,
        "USERPROFILE": str(home),
        "LOCALAPPDATA": str(local),
        "APPDATA": str(appdata),
        "TEMP": str(temp),
        "ProgramFiles": str(tmp_path / "office"),
    }
    dest = local / "PresentationDirector"

    def run(target, install=False):
        args = [
            shutil.which("pwsh"),
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(harness),
            "-Target",
            str(target),
        ]
        if install:
            args.append("-Install")
        result = subprocess.run(args, env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout

    assert "WPS" in run(package / "install.ps1", True)
    assert (dest / "engine/host-skill/SKILL.md").read_text() == "v1"
    assert "presentation-director" in json.loads(wb.read_text())["mcpServers"]
    skill_file.write_text("v2")
    (files / "old-only").unlink()
    run(package / "install.ps1", True)
    assert (dest / "engine/host-skill/SKILL.md").read_text() == "v2"
    assert not (dest / "old-only").exists()
    assert data.read_bytes() == b"keep user deck"
    run(dest / "uninstall.ps1")
    run(files / "uninstall.ps1")
    assert not dest.exists()
    assert json.loads(wb.read_text()) == other
    assert json.loads(desktop.read_text()) == other
    assert tomllib.loads(codex.read_text()) == {"mcp_servers": {"other": {"command": "keep"}}}
    assert data.read_bytes() == b"keep user deck"
    assert config.read_bytes() == b"keep Necto config"
