from __future__ import annotations

import json
import shutil
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import anyio
import pytest

from engine import render_check
from engine.core import Engine, EngineError

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = (ROOT / "engine" / "samples" / "weekly-report.json").read_text(encoding="utf-8")
HAS_NODE = (
    shutil.which("node") is not None and (ROOT / "engine" / "generator" / "node_modules").exists()
)


def confirm_like_user(eng: Engine, task: str, output_format: str | None = None) -> None:
    """Walk intake -> visual -> confirm through the real confirmation server, as the form posts do."""
    task_dir = eng.task_dir(task)
    url = eng.open_confirmation(task, open_browser=False)["url"]
    base = url.rsplit("/", 1)[0]
    urlopen(url, timeout=5).read()
    token = (task_dir / "status" / "confirm.token").read_text(encoding="utf-8").strip()

    def post(path: str, data: dict[str, str]) -> None:
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        req = Request(base + path, data=urlencode(data).encode(), method="POST", headers=headers)
        urlopen(req, timeout=5).read()

    intake = {"director_token": token}
    if output_format:
        intake["output_format"] = output_format
    post("/api/intake", intake)
    selection = json.loads((task_dir / "intake-selection.json").read_text(encoding="utf-8"))
    candidates = eng.pd.build_visual_candidates(
        "x", selection["selections"], selection.get("figma_source_packet", {})
    )
    post(
        "/api/visual-inspiration", {"director_token": token, "visual_candidate": candidates[0].key}
    )
    post("/api/confirm", {"director_token": token, "confirm_token": token})
    eng.close_confirmation(task)


@pytest.fixture(autouse=True)
def _render_with_available_office_in_tests(monkeypatch: pytest.MonkeyPatch) -> None:
    # Actual rendered text is now checked; do not force the historically broken
    # Mac LibreOffice CJK renderer when the native PowerPoint renderer is available.
    renderer = render_check.find_pptx_renderer()
    if renderer is not None:
        monkeypatch.setenv("PD_PPTX_RENDERER", renderer[0])


@pytest.fixture()
def eng(tmp_path: Path) -> Engine:
    return Engine(tmp_path / "ws")


def test_new_task_preselects_pptx_without_ai_images(eng: Engine) -> None:
    task = eng.start_task("做一份周报")["task"]
    draft = json.loads((eng.task_dir(task) / "brief-draft.json").read_text(encoding="utf-8"))
    assert draft["selections"]["output_format"]["value"] == "pptx"
    assert draft["selections"]["image_policy"]["value"] == "none"


def test_generate_is_refused_until_the_user_confirms(eng: Engine) -> None:
    task = eng.start_task("做一份周报")["task"]
    with pytest.raises(EngineError, match="生成前检查没有通过"):
        eng.generate(task, SAMPLE)
    assert eng.status(task)["ready_to_generate"] is False


def test_unknown_task_is_reported(eng: Engine) -> None:
    with pytest.raises(EngineError, match="任务不存在"):
        eng.status("nope")


@pytest.mark.skipif(not HAS_NODE, reason="node or generator deps missing")
def test_full_flow_generate_check_export(eng: Engine, tmp_path: Path) -> None:
    task = eng.start_task("用这份项目周报，做一份 6 页中文 PPT")["task"]
    confirm_like_user(eng, task)
    assert eng.status(task)["ready_to_generate"] is True

    bad = json.loads(SAMPLE)
    bad["slides"][3]["table"]["rows"][0].pop()
    with pytest.raises(EngineError, match="逐页内容格式不对"):
        eng.generate(task, json.dumps(bad, ensure_ascii=False))

    first = eng.generate(task, SAMPLE)
    assert first["version"] == "v1" and Path(first["pptx"]).is_file()
    contract = json.loads((Path(first["pptx"]).parent / "visual-contract.json").read_text())
    assert contract == eng._confirmed_design(eng.status(task)["confirmed_brief"])
    with pytest.raises(EngineError, match="还没有做渲染检查"):
        eng.export(task)

    report = eng.render_check(task)
    if render_check.find_pptx_renderer() is None:
        assert not report["passed"] and any("LibreOffice" in i for i in report["issues"])
        with pytest.raises(EngineError, match="检查没有通过"):
            eng.export(task)
        return
    assert report["passed"], report["issues"]
    assert report["pages"] == 6 and Path(report["contact_sheet"]).is_file()

    assert eng.generate(task, SAMPLE)["version"] == "v2"
    exported = eng.export(task, "v1", str(tmp_path / "out"))
    assert Path(exported["pptx"]).name == "星河项目第 12 周进展汇报.pptx"
    assert [v["version"] for v in eng.status(task)["versions"]] == ["v1", "v2"]


@pytest.mark.skipif(not HAS_NODE, reason="node or generator deps missing")
def test_render_check_flags_overflowing_text(tmp_path: Path) -> None:
    import subprocess

    from engine.core import GENERATOR
    from engine.deck_spec import DeckSpec

    from pptx import Presentation
    from pptx.util import Inches

    spec = json.loads(SAMPLE)
    spec["slides"] = [
        {"layout": "bullets", "title": "Overflow fixture", "bullets": ["First line", "Second line", "Third line"]}
    ]
    path = tmp_path / "spec.json"
    path.write_text(DeckSpec.model_validate(spec).model_dump_json(), encoding="utf-8")
    pptx = tmp_path / "long.pptx"
    subprocess.run(["node", str(GENERATOR), str(path), str(pptx)], check=True, capture_output=True)
    # Deliberately constrain a native box in the middle of the page: all words
    # can still appear on the PDF page, but cannot fit their assigned region.
    prs = Presentation(pptx)
    box = next(sh for sh in prs.slides[0].shapes if sh.has_text_frame and "First line" in sh.text)
    box.top = Inches(3)
    box.height = Inches(.35)
    prs.save(pptx)
    if render_check.find_pptx_renderer() is None:
        pytest.skip("no office renderer installed")
    report = render_check.check(pptx, "long", 1, tmp_path / "profile")
    assert not report.passed
    assert any("文字溢出所属区域" in i for i in report.issues), report.issues


def test_mcp_server_lists_tools_and_passes_refusals_through(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PD_WORKSPACE", str(tmp_path / "ws"))
    from mcp.server.mcpserver.exceptions import ToolError

    from engine import mcp_server

    monkeypatch.setattr(mcp_server, "_engine", None)

    async def run() -> None:
        names = [t.name for t in await mcp_server.server.list_tools()]
        assert names == [
            "start_task",
            "open_confirmation",
            "wait_for_confirmation",
            "get_status",
            "generate",
            "render_check",
            "export",
        ]
        task = mcp_server.start_task("做一份周报")["task"]
        with pytest.raises(ToolError, match="生成前检查没有通过"):
            await mcp_server.server.call_tool(
                "generate", {"task": task, "deck_spec": json.loads(SAMPLE)}
            )

    anyio.run(run)


def test_confirmed_palette_overrides_model_theme() -> None:
    brief = {
        "visual_direction": {
            "selected_candidate": {"palette": ["#ffffff", "#0f172a", "#7c3aed", "#06b6d4"]}
        }
    }
    without_theme = json.loads(Engine._apply_confirmed_palette(SAMPLE, brief))
    assert without_theme["theme"] == {
        "background": "#ffffff",
        "text": "#0f172a",
        "accent": "#7c3aed",
        "accent2": "#06b6d4",
    }
    own = json.loads(SAMPLE)
    own["theme"] = {"accent": "#ff0000"}
    kept = json.loads(Engine._apply_confirmed_palette(json.dumps(own), brief))
    assert kept["theme"] == without_theme["theme"]


def test_visual_preference_reorders_but_does_not_remove_candidates(eng: Engine) -> None:
    selections = {
        "audience": {"value": "teachers-researchers"},
        "deck_type": {"value": "engineering-platform"},
        "visual_freedom": {"value": "technical"},
    }
    candidates = eng.pd.build_visual_candidates("Necto", selections)
    assert candidates[0].key == "tech-blueprint"
    assert len(candidates) == len({c.key for c in candidates}) == 6
    assert all(c.design and c.design["font_cjk"] == "Microsoft YaHei" for c in candidates)
    selected = eng.pd.apply_visual_selection(
        {"topic": "Necto", "selections": selections}, {"visual_candidate": ["business-report"]}
    )
    assert selected["visual_direction"]["selected_candidate"]["key"] == "business-report"
    assert eng._confirmed_design(selected) == selected["visual_direction"]["selected_candidate"]["design"]


def test_legacy_confirmation_keeps_its_candidate(eng: Engine) -> None:
    old = {"topic": "Necto", "visual_direction": {"selected_candidate": {"key": "tech-blueprint"}}}
    design = eng._confirmed_design(old)
    assert design is not None and design["decoration"] == "grid"
    assert render_check._normalized_text("⼝⽂") == "口文"


def test_wait_for_confirmation_returns_once_the_user_clicks(eng: Engine) -> None:
    task = eng.start_task("做一份周报")["task"]
    waiting = eng.wait_for_confirmation(task, timeout_s=1.5)
    assert waiting["still_waiting"] is True and waiting["confirmed"] is False

    import threading

    clicker = threading.Timer(1.0, confirm_like_user, args=(eng, task))
    clicker.start()
    done = eng.wait_for_confirmation(task, timeout_s=20)
    clicker.join()
    assert done["still_waiting"] is False and done["ready_to_generate"] is True


def test_html_deck_is_self_contained(tmp_path: Path) -> None:
    from engine.deck_spec import DeckSpec
    from engine.html_deck import build_html

    out = build_html(
        DeckSpec.model_validate_json(SAMPLE), "corporate-clean", tmp_path / "deck.html"
    )
    html = out.read_text(encoding="utf-8")
    assert html.count('<section class="slide') == 6
    assert "<svg" in html and '<table class="pd-table">' in html and 'class="notes"' in html
    # Nothing is fetched at open time: no external stylesheets, imports or scripts.
    assert "pd-check" in html and '<link rel="stylesheet"' not in html
    assert "@import" not in html and "<script src=" not in html


@pytest.mark.skipif(not HAS_NODE, reason="node or generator deps missing")
def test_both_formats_generate_check_and_export(eng: Engine, tmp_path: Path) -> None:
    task = eng.start_task("做一份演示")["task"]
    confirm_like_user(eng, task, "both")
    built = eng.generate(task, SAMPLE)
    assert Path(built["pptx"]).is_file() and Path(built["html"]).is_file()
    report = eng.render_check(task)
    assert set(report["formats"]) == {"pptx", "html"}
    if render_check.find_pptx_renderer() is None or render_check.find_browser() is None:
        pytest.skip("required renderer missing on this machine")
    assert report["passed"], report["issues"]
    exported = eng.export(task, dest_dir=str(tmp_path / "out"))
    assert exported["pptx"].endswith(".pptx") and exported["html"].endswith(".html")


def test_office_app_is_preferred_over_libreoffice(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PD_PPTX_RENDERER", raising=False)
    found = render_check.find_pptx_renderer()
    if found is None or found[0] == "libreoffice":
        pytest.skip("no PowerPoint, WPS or Keynote on this machine")
    assert found[0] in {"powerpoint-mac", "keynote", "powerpoint-win", "wps"}


@pytest.mark.parametrize(
    "servers,powerpoint,wps",
    [
        ({"PowerPoint.Application": ("POWERPNT.EXE /Automation", 64)}, ("PowerPoint.Application", 64), None),
        ({"PowerPoint.Application": ("wpp.exe /Automation", 32)}, None, ("PowerPoint.Application", 32)),
        ({"KWPP.Application": ("wpp.exe /Automation", 32), "PowerPoint.Application": ("POWERPNT.EXE", 64)}, ("PowerPoint.Application", 64), ("KWPP.Application", 32)),
        ({"PowerPoint.Application": ("unknown.exe", 64)}, None, None),
    ],
)
def test_windows_renderer_resolves_actual_com_server(monkeypatch, servers, powerpoint, wps):
    monkeypatch.setattr(render_check, "_windows_com_server", servers.get)
    assert render_check._windows_renderer_registration("powerpoint-win") == powerpoint
    assert render_check._windows_renderer_registration("wps") == wps


def test_wps_render_uses_resolved_progid_and_registry_view(monkeypatch, tmp_path):
    monkeypatch.setattr(render_check, "_windows_com_server", {"PowerPoint.Application": ("wpp.exe /Automation", 32)}.get)
    calls = []
    monkeypatch.setattr(render_check, "_windows_com_to_pdf", lambda *args: calls.append(args))
    pptx, pdf = tmp_path / "in.pptx", tmp_path / "out.pdf"
    render_check.pptx_to_pdf("wps", pptx, pdf, tmp_path / "profile")
    assert calls == [("PowerPoint.Application", pptx, pdf, 32)]

@pytest.mark.skipif(not HAS_NODE, reason="node or generator deps missing")
def test_advisory_warnings_do_not_block_export(eng, tmp_path, monkeypatch):
    from engine.deck_spec import DeckSpec

    task = eng.start_task("质量警告回归")["task"]
    confirm_like_user(eng, task, "both")
    version_dir = eng.task_dir(task) / "v1"
    version_dir.mkdir()
    quote = {"layout": "quote", "title": "Quote", "quote": "Short", "attribution": "Example"}
    plain = {"layout": "bullets", "title": "Bullets", "bullets": ["Short content"]}
    spec = DeckSpec.model_validate(
        {
            "spec_version": "1",
            "title": "Advisory test",
            "slides": [plain, plain, plain, plain, quote, plain, plain],
        }
    )
    eng._build(spec, version_dir, ("pptx", "html"))
    for name in ("check", "check_html"):
        monkeypatch.setattr(
            render_check, name, lambda *args: render_check.CheckReport("v1", "test", 7, 7)
        )
    report = eng.render_check(task)
    assert report["passed"] and report["issues"] == []
    warnings = report["warnings"]
    assert len(warnings) == 1
    assert warnings[0]["page"] == 1 and "1–4" in warnings[0]["issue"]
    assert all(set(w) == {"page", "issue", "suggestion"} and w["suggestion"] for w in warnings)
    assert json.loads((version_dir / "check-report.json").read_text())["warnings"] == warnings
    assert eng.render_check(task)["warnings"] == warnings
    exported = eng.export(task, dest_dir=str(tmp_path / "out"))
    assert Path(exported["pptx"]).is_file() and Path(exported["html"]).is_file()
    # A genuine hard issue remains blocking even when the advisory list exists.
    monkeypatch.setattr(
        render_check,
        "check",
        lambda *args: render_check.CheckReport("v1", "test", 7, 7, issues=["文字溢出所属区域"]),
    )
    report = eng.render_check(task)
    assert not report["passed"] and report["warnings"] == warnings
    with pytest.raises(EngineError, match="检查没有通过"):
        eng.export(task)


def test_layout_warnings_html_only_and_legacy_report(eng, tmp_path, monkeypatch):
    from engine.deck_spec import DeckSpec

    plain = {"layout": "bullets", "title": "Bullets", "bullets": ["Short content"]}
    quote = {"layout": "quote", "title": "Quote", "quote": "Short", "attribution": "Example"}
    # Two repeated pages are not a warning; two separated runs of three are.
    spec = DeckSpec.model_validate(
        {
            "spec_version": "1",
            "title": "Layout test",
            "slides": [plain, plain, quote, plain, plain, plain, quote, plain, plain, plain],
        }
    )
    out = tmp_path / "html"
    out.mkdir()
    eng._build(spec, out, ("html",))
    monkeypatch.setattr(
        render_check, "check_html", lambda *args: render_check.CheckReport("v1", "test", 10, 10)
    )
    report = eng._check_outputs(out, "v1", 10)
    assert report["passed"] and [w["page"] for w in report["warnings"]] == [4, 8]
    # Older PPTX versions use the same content-based warnings.
    (out / "final.pptx").touch()
    monkeypatch.setattr(
        render_check, "check", lambda *args: render_check.CheckReport("v1", "test", 10, 10)
    )
    assert eng._check_outputs(out, "v1", 10)["warnings"] == report["warnings"]


@pytest.mark.skipif(not HAS_NODE, reason="node or generator deps missing")
@pytest.mark.parametrize("failure", [False, True])
def test_resolved_assets_are_temporary(eng, tmp_path, monkeypatch, failure):
    import subprocess

    from PIL import Image

    from engine.deck_spec import DeckSpec

    source = tmp_path / "authorized.png"
    Image.new("RGB", (320, 180)).save(source)
    spec = DeckSpec.model_validate(
        {
            "spec_version": "1",
            "title": "Asset test",
            "slides": [
                {
                    "layout": "screenshot",
                    "title": "Screenshot",
                    "image_path": str(source),
                    "bullets": ["One", "Two"],
                }
            ],
        }
    )
    assets = eng._screenshot_assets(spec, {"sources": [{"path": str(source)}]})
    assert assets
    out = tmp_path / "deck"
    out.mkdir()
    seen = []
    original_run = subprocess.run

    def run(command, **kwargs):
        asset_path = Path(command[-1])
        assert asset_path.name == "resolved-assets.json" and asset_path.parent != out
        assert json.loads(asset_path.read_text()) == assets
        seen.append(asset_path)
        if failure:
            return subprocess.CompletedProcess(command, 1, "", "synthetic failure")
        return original_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)
    if failure:
        with pytest.raises(EngineError, match="synthetic failure"):
            eng._build(spec, out, ("pptx",), assets=assets)
    else:
        from pptx import Presentation

        eng._build(spec, out, ("pptx", "html"), assets=assets)
        assert any(s.shape_type == 13 for s in Presentation(out / "final.pptx").slides[0].shapes)
        assert "data:image/png;base64," in (out / "final.html").read_text()
    assert len(seen) == 1 and not seen[0].exists() and not seen[0].parent.exists()
    assert not (out / "resolved-assets.json").exists()
