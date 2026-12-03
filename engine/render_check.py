"""Render a deck page by page with the office app already on the computer (PowerPoint, WPS or
Keynote; LibreOffice only as a last resort) and run a structural layout check on the file itself.

The report is written next to the PPTX in its version folder; export only accepts a version whose
report passed.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

EMU_PER_PT = 12700
CANDIDATE_SOFFICE = (
    Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "LibreOffice/program/soffice.exe",
    Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"))
    / "LibreOffice/program/soffice.exe",
    Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
)


@dataclass
class CheckReport:
    version: str
    renderer: str
    expected_pages: int
    pages: int
    images: list[str] = field(default_factory=list)
    contact_sheet: str = ""
    issues: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.pages == self.expected_pages and not self.issues

    def to_json(self) -> dict[str, object]:
        data = asdict(self)
        data["passed"] = self.passed
        return data


def find_soffice() -> Path | None:
    configured = os.environ.get("PD_SOFFICE")
    if configured and Path(configured).is_file():
        return Path(configured)
    on_path = shutil.which("soffice") or shutil.which("soffice.exe")
    if on_path:
        return Path(on_path)
    for candidate in CANDIDATE_SOFFICE:
        if candidate.is_file():
            return candidate
    return None


def soffice_version(soffice: Path) -> str:
    # On Windows soffice.exe is a GUI program and prints nothing; its console twin soffice.com does.
    console = soffice.with_suffix(".com")
    if soffice.suffix.lower() == ".exe" and console.is_file():
        soffice = console
    try:
        out = subprocess.run(
            [str(soffice), "--version"], capture_output=True, text=True, timeout=60
        ).stdout
    except (OSError, subprocess.TimeoutExpired):
        return "LibreOffice (version unknown)"
    return " ".join(out.split()[:2]) or "LibreOffice"


MAC_POWERPOINT = Path("/Applications/Microsoft PowerPoint.app")
MAC_KEYNOTE = Path("/Applications/Keynote.app")
# Sandboxed Mac apps can read and write their own container without asking the user for file access.
MAC_CONTAINERS = {
    "powerpoint": Path.home() / "Library/Containers/com.microsoft.Powerpoint/Data/Documents",
    "keynote": Path.home() / "Library/Containers/com.apple.iWork.Keynote/Data/Documents",
}


def _windows_com_server(progid: str) -> tuple[str, int] | None:
    """Return the actual COM server command and its registry view (64 or 32)."""
    import winreg

    for bits, view in ((64, winreg.KEY_WOW64_64KEY), (32, winreg.KEY_WOW64_32KEY)):
        try:
            access = winreg.KEY_READ | view
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, progid + r"\CLSID", 0, access) as key:
                clsid = winreg.QueryValueEx(key, "")[0]
            with winreg.OpenKey(
                winreg.HKEY_CLASSES_ROOT, rf"CLSID\{clsid}\LocalServer32", 0, access
            ) as key:
                server = str(winreg.QueryValueEx(key, "")[0])
            if server:
                return server, bits
        except OSError:
            continue
    return None


def _windows_renderer_registration(kind: str) -> tuple[str, int] | None:
    # WPS editions differ: some expose KWPP.Application, others only the
    # PowerPoint.Application compatibility alias. Resolve the actual executable.
    progids = ("KWPP.Application", "PowerPoint.Application") if kind == "wps" else ("PowerPoint.Application",)
    for progid in progids:
        entry = _windows_com_server(progid)
        if entry is None:
            continue
        server, bits = entry
        server = server.lower()
        is_wps = "wpp.exe" in server or ("wps.exe" in server and (progid == "KWPP.Application" or "/wpp" in server))
        if (kind == "wps" and is_wps) or (kind == "powerpoint-win" and "powerpnt.exe" in server):
            return progid, bits
    return None


def find_pptx_renderer() -> tuple[str, str] | None:
    """The office app already on this computer, preferred over LibreOffice: (kind, display name)."""
    forced = os.environ.get("PD_PPTX_RENDERER")
    if sys.platform == "darwin":
        options = [
            ("powerpoint-mac", "PowerPoint", MAC_POWERPOINT.is_dir()),
            ("keynote", "Keynote", MAC_KEYNOTE.is_dir()),
        ]
    elif os.name == "nt":
        options = [
            (
                "powerpoint-win",
                "PowerPoint",
                _windows_renderer_registration("powerpoint-win") is not None,
            ),
            ("wps", "WPS", _windows_renderer_registration("wps") is not None),
        ]
    else:
        options = []
    soffice = find_soffice()
    options.append(
        ("libreoffice", soffice_version(soffice) if soffice else "LibreOffice", soffice is not None)
    )
    for kind, name, available in options:
        if available and (forced is None or forced == kind):
            return kind, name
    return None


def _osascript(script: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["osascript", "-e", script], capture_output=True, text=True, timeout=300, check=False
    )


def _mac_app_to_pdf(app: str, pptx: Path, pdf: Path) -> str | None:
    work = MAC_CONTAINERS[app] / "PresentationDirector" / uuid.uuid4().hex
    work.mkdir(parents=True, exist_ok=True)
    try:
        src, out = work / "deck.pptx", work / "deck.pdf"
        shutil.copyfile(pptx, src)
        if app == "powerpoint":
            script = f"""
set wasRunning to application "Microsoft PowerPoint" is running
with timeout of 240 seconds
  tell application "Microsoft PowerPoint"
    open POSIX file "{src}"
    -- The file just opened is the active presentation; PowerPoint's "whose full name" lookup is unreliable.
    save active presentation in POSIX file "{out}" as save as PDF
    close active presentation saving no
    if not wasRunning then quit saving no
  end tell
end timeout"""
        else:
            script = f"""
set wasRunning to application "Keynote" is running
with timeout of 240 seconds
  tell application "Keynote"
    set theDoc to open POSIX file "{src}"
    export theDoc to POSIX file "{out}" as PDF
    close theDoc saving no
    if not wasRunning then quit
  end tell
end timeout"""
        result = _osascript(script)
        if out.is_file():
            shutil.copyfile(out, pdf)
        elif result.returncode:
            issue = f"osascript 退出码 {result.returncode}"
            stderr = result.stderr.strip()
            return f"{issue}：{stderr}" if stderr else issue
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return None


def _windows_com_to_pdf(progid: str, pptx: Path, pdf: Path, bits: int = 64) -> None:
    # PowerPoint and WPS share the PowerPoint object model; 32 = ppSaveAsPDF.
    script = (
        "$ErrorActionPreference='Stop';"
        f"$app=New-Object -ComObject {progid};"
        "$p=$app.Presentations.Open($env:PD_IN,-1,0,0);"
        "try{$p.SaveAs($env:PD_OUT,32)}catch{$p.ExportAsFixedFormat($env:PD_OUT,2)};"
        "$p.Close();if($app.Presentations.Count -eq 0){$app.Quit()}"
    )
    # Match the COM registry view. A 64-bit Python process otherwise cannot
    # reliably activate the 32-bit-only WPS compatibility registration.
    powershell32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "SysWOW64/WindowsPowerShell/v1.0/powershell.exe"
    powershell = str(powershell32) if bits == 32 and powershell32.is_file() else "powershell"
    subprocess.run(
        [powershell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
        capture_output=True,
        timeout=300,
        check=False,
        env={**os.environ, "PD_IN": str(pptx.resolve()), "PD_OUT": str(pdf.resolve())},
    )


def _libreoffice_to_pdf(soffice: Path, pptx: Path, pdf: Path, profile_dir: Path) -> None:
    profile_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        # A private profile keeps headless runs independent of the user's own LibreOffice settings.
        subprocess.run(
            [
                str(soffice),
                f"-env:UserInstallation={profile_dir.resolve().as_uri()}",
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                tmp,
                str(pptx),
            ],
            capture_output=True,
            timeout=300,
            check=False,
        )
        produced = Path(tmp) / (pptx.stem + ".pdf")
        if produced.is_file():
            shutil.copyfile(produced, pdf)


def pptx_to_pdf(kind: str, pptx: Path, pdf: Path, profile_dir: Path) -> str | None:
    if kind == "powerpoint-mac":
        return _mac_app_to_pdf("powerpoint", pptx, pdf)
    elif kind == "keynote":
        return _mac_app_to_pdf("keynote", pptx, pdf)
    elif kind in {"powerpoint-win", "wps"}:
        registration = _windows_renderer_registration(kind)
        if registration is not None:
            progid, bits = registration
            _windows_com_to_pdf(progid, pptx, pdf, bits)
    else:
        soffice = find_soffice()
        if soffice:
            _libreoffice_to_pdf(soffice, pptx, pdf, profile_dir)
    return None


def pdf_to_images(pdf_path: Path, slides_dir: Path, scale: float = 1.5) -> list[Path]:
    import pypdfium2 as pdfium

    slides_dir.mkdir(parents=True, exist_ok=True)
    if not pdf_path.is_file():
        return []
    pdf = pdfium.PdfDocument(str(pdf_path))
    images: list[Path] = []
    for i in range(len(pdf)):
        image_path = slides_dir / f"slide-{i + 1:02d}.png"
        pdf[i].render(scale=scale).to_pil().save(image_path)
        images.append(image_path)
    pdf.close()
    return images


def contact_sheet(images: list[Path], target: Path, columns: int = 3) -> None:
    from PIL import Image

    thumbs = []
    for path in images:
        with Image.open(path) as im:
            im.thumbnail((640, 360))
            thumbs.append(im.copy())
    if not thumbs:
        return
    w, h = thumbs[0].size
    rows = math.ceil(len(thumbs) / columns)
    gap = 12
    sheet = Image.new(
        "RGB", (columns * w + (columns + 1) * gap, rows * h + (rows + 1) * gap), "#e5e7eb"
    )
    for i, thumb in enumerate(thumbs):
        x = gap + (i % columns) * (w + gap)
        y = gap + (i // columns) * (h + gap)
        sheet.paste(thumb, (x, y))
    sheet.save(target)


def structure_issues(pptx: Path) -> list[str]:
    """Native object bounds; text fit is checked against the rendered PDF, not estimated."""
    from pptx import Presentation

    prs = Presentation(str(pptx))
    slide_w, slide_h = prs.slide_width, prs.slide_height
    tolerance = EMU_PER_PT * 2
    issues: list[str] = []
    for index, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            if shape.left is None or shape.width is None:
                continue
            # PptxGenJS can write a nominal table frame height rather than the total
            # native row height; use the actual grid for tables.
            height = sum(row.height for row in shape.table.rows) if shape.has_table else shape.height
            right = shape.left + shape.width
            bottom = shape.top + height
            if (
                shape.left < -tolerance
                or shape.top < -tolerance
                or right > slide_w + tolerance
                or bottom > slide_h + tolerance
            ):
                issues.append(f"第 {index} 页：「{shape.name}」超出页面范围")
    return issues


def _normalized_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return "".join(c for c in text if not c.isspace() and c not in "•·\u200b\ufeff")


def _text_regions(slide: object):
    """Visible native text frames and individual table cells in slide EMUs."""
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text.strip():
            yield shape.text_frame.text, (shape.left, shape.top, shape.width, shape.height)
        if shape.has_table:
            y = shape.top
            for row in shape.table.rows:
                x = shape.left
                for col, cell in zip(shape.table.columns, row.cells, strict=True):
                    if cell.text.strip():
                        yield cell.text, (x, y, col.width, row.height)
                    x += col.width
                y += row.height


def rendered_text_issues(pptx: Path, pdf_path: Path) -> list[str]:
    """Check that expected editable text survives export and lies in its own region.

    PDFium reports glyph bounds in bottom-left PDF coordinates. Map the PPTX
    regions to that coordinate system, retaining a small glyph-metric tolerance.
    Chart labels are not native text frames and are outside this particular check.
    """
    import pypdfium2 as pdfium
    from pptx import Presentation

    prs = Presentation(str(pptx))
    issues: list[str] = []
    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        for idx, slide in enumerate(prs.slides):
            if idx >= len(pdf):
                break  # page count is checked by the caller
            page = pdf[idx]
            textpage = page.get_textpage()
            try:
                page_w, page_h = page.get_size()
                sx, sy = page_w / prs.slide_width, page_h / prs.slide_height
                chars: list[str] = []
                boxes: list[tuple[float, float, float, float]] = []
                for i in range(textpage.count_chars()):
                    value = _normalized_text(textpage.get_text_range(i, 1))
                    if not value:
                        continue
                    box = textpage.get_charbox(i)
                    chars.extend(value)
                    boxes.extend([box] * len(value))
                rendered = "".join(chars)
                tolerance = 3.0  # PDF points: glyph overhang, not a layout allowance
                for raw, (x, y, w, h) in _text_regions(slide):
                    expected = _normalized_text(raw)
                    if not expected:
                        continue
                    left, top = x * sx, page_h - y * sy
                    right, bottom = (x + w) * sx, page_h - (y + h) * sy
                    found = rendered.find(expected)
                    matched = False
                    while found >= 0:
                        glyphs = boxes[found:found + len(expected)]
                        if all(
                            l >= left - tolerance and b >= bottom - tolerance
                            and r <= right + tolerance and t <= top + tolerance
                            for l, b, r, t in glyphs
                        ):
                            matched = True
                            break
                        found = rendered.find(expected, found + 1)
                    if not matched:
                        snippet = raw.strip().splitlines()[0][:24]
                        reason = "文字溢出所属区域" if expected in rendered else "渲染后文字缺失或不完整"
                        issues.append(f"第 {idx + 1} 页：{reason}（「{snippet}」）；请缩短文字或调整版式")
            finally:
                textpage.close()
                page.close()
    finally:
        pdf.close()
    return issues


def check(pptx: Path, version: str, expected_pages: int, profile_dir: Path) -> CheckReport:
    out_dir = pptx.parent
    renderer = find_pptx_renderer()
    issues = structure_issues(pptx)
    if renderer is None:
        report = CheckReport(version, "none", expected_pages, 0, issues=issues)
        report.issues.append("没有找到 PowerPoint、WPS、Keynote 或 LibreOffice，无法逐页出图检查")
    else:
        kind, name = renderer
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "deck.pdf"
            render_issue = pptx_to_pdf(kind, pptx, pdf, profile_dir)
            if render_issue:
                issues.append(f"{name} 导出 PDF 失败（{render_issue}）")
            images = pdf_to_images(pdf, out_dir / "slides")
            if pdf.is_file():
                issues.extend(rendered_text_issues(pptx, pdf))
        sheet = out_dir / "contact-sheet.png"
        contact_sheet(images, sheet)
        report = CheckReport(
            version,
            name,
            expected_pages,
            len(images),
            images=[str(p) for p in images],
            contact_sheet=str(sheet) if images else "",
            issues=issues,
        )
        if len(images) != expected_pages:
            report.issues.append(f"{name} 出图得到 {len(images)} 页，应为 {expected_pages} 页")
    return report


# ---- HTML decks: checked with the Chromium browser already on the machine (Edge on Windows) ----

CANDIDATE_BROWSERS = (
    Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"))
    / "Microsoft/Edge/Application/msedge.exe",
    Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
    / "Microsoft/Edge/Application/msedge.exe",
    Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
    / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
)


def find_browser() -> Path | None:
    configured = os.environ.get("PD_BROWSER")
    if configured and Path(configured).is_file():
        return Path(configured)
    for candidate in CANDIDATE_BROWSERS:
        if candidate.is_file():
            return candidate
    for name in ("msedge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


def _headless(browser: Path, profile_dir: Path, *args: str) -> subprocess.CompletedProcess[str]:
    # A separate profile keeps the headless run apart from the user's own open browser windows.
    profile_dir.mkdir(parents=True, exist_ok=True)
    return subprocess.run(
        [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile_dir}",
            "--window-size=1600,900",
            "--virtual-time-budget=5000",
            *args,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        check=False,
    )


def html_issues(html: Path, browser: Path, profile_dir: Path) -> tuple[int, list[str]]:
    """Slide count and overflow problems as measured by the deck's own ?pd-check script."""
    import html as html_lib
    import re

    dom = _headless(
        browser, profile_dir, "--dump-dom", html.resolve().as_uri() + "?pd-check"
    ).stdout
    match = re.search(r'data-pd-check="([^"]*)"', dom)
    if not match:
        return 0, ["浏览器没有返回版面检查结果"]
    results = json.loads(html_lib.unescape(match.group(1)))
    issues = [
        f"第 {r['slide']} 页（HTML）：内容超出页面（「{'」「'.join(r['overflow'])}」）"
        for r in results
        if r["overflow"]
    ]
    return len(results), issues


def render_html_pages(html: Path, out_dir: Path, browser: Path, profile_dir: Path) -> list[Path]:
    import pypdfium2 as pdfium

    slides_dir = out_dir / "html-slides"
    slides_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        pdf_path = Path(tmp) / "deck.pdf"
        _headless(
            browser,
            profile_dir,
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html.resolve().as_uri(),
        )
        if not pdf_path.is_file():
            return []
        pdf = pdfium.PdfDocument(str(pdf_path))
        images = []
        for i in range(len(pdf)):
            image_path = slides_dir / f"slide-{i + 1:02d}.png"
            pdf[i].render(scale=1.0).to_pil().save(image_path)
            images.append(image_path)
        pdf.close()
    return images


def check_html(html: Path, version: str, expected_pages: int, profile_dir: Path) -> CheckReport:
    out_dir = html.parent
    browser = find_browser()
    if browser is None:
        return CheckReport(
            version, "none", expected_pages, 0, issues=["未找到 Edge 或 Chrome，无法检查 HTML 演示"]
        )
    measured, issues = html_issues(html, browser, profile_dir)
    images = render_html_pages(html, out_dir, browser, profile_dir)
    sheet = out_dir / "html-contact-sheet.png"
    contact_sheet(images, sheet)
    report = CheckReport(
        version,
        browser.stem,
        expected_pages,
        len(images),
        images=[str(p) for p in images],
        contact_sheet=str(sheet) if images else "",
        issues=issues,
    )
    if measured != expected_pages:
        report.issues.append(f"HTML 检查到 {measured} 页，应为 {expected_pages} 页")
    if len(images) != expected_pages:
        report.issues.append(f"HTML 打印得到 {len(images)} 页，应为 {expected_pages} 页")
    return report
