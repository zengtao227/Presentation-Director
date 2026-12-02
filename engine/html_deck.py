"""Build a self-contained HTML deck from deck-spec v1 using the bundled pakco-html theme and runtime.

Everything (base CSS, theme, runtime, charts as inline SVG) is inlined into one file so the deck opens
offline by double-click and can be sent as a single attachment.
"""

from __future__ import annotations

import json
import math
from html import escape
from pathlib import Path

from engine.deck_spec import (
    ArchitectureSlide,
    BentoSlide,
    BulletsSlide,
    Chart,
    ChartSlide,
    ClosingSlide,
    ComparisonSlide,
    CoverSlide,
    DeckSpec,
    MetricsSlide,
    ProcessSlide,
    QuoteSlide,
    ScreenshotSlide,
    SectionSlide,
    TableSlide,
    TwoColumnSlide,
)

PAKCO_ASSETS = (
    Path(__file__).resolve().parent.parent / "skills" / "html-deck" / "pakco-html" / "assets"
)
DEFAULT_THEME = "corporate-clean"
SERIES_COLORS = ("var(--accent)", "var(--accent-2)", "var(--accent-3)", "var(--text-3)")

# Layout additions for the engine layouts; colours come from the pakco theme variables.
ENGINE_CSS = """
/* Web composition based on the bundled MIT pakco full-deck templates:
   product-launch (hero), pitch-deck (metrics), tech-sharing (numbered rows),
   knowledge-arch-blueprint (technical diagrams). Content is not copied. */
:root{--font-sans:Arial,'Microsoft YaHei','PingFang SC',sans-serif;--font-display:var(--font-sans)}
html,body{width:100%;height:100%;overflow:hidden}
body{display:flex;align-items:center;justify-content:center;background:var(--bg-soft)}
.deck{width:1600px;height:900px;flex:none;zoom:min(calc(100vw / 1600px),calc(100vh / 900px));background:var(--bg)}
.deck:fullscreen .slide{margin:auto}
.slide{width:1600px;height:900px;padding:64px 80px 80px;justify-content:flex-start;isolation:isolate;
  background:radial-gradient(ellipse at 97% 0%,color-mix(in srgb,var(--accent-2) 13%,transparent),transparent 52%),var(--bg)}
.slide> :not(.deck-footer):not(.notes){position:relative;min-width:0}
.pd-title{font-size:56px;line-height:1.15;letter-spacing:-.035em;margin:0;font-weight:800;overflow-wrap:anywhere;flex:none}
.pd-rule{width:92px;height:5px;background:var(--grad);border-radius:3px;margin:18px 0 28px;flex:none}
.deck-footer{left:80px;right:80px;bottom:26px;font-size:18px;border-top:1px solid var(--border);padding-top:12px}
.pd-stage{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:24px}
.pd-stage h3,.pd-stage h4{font-size:38px;font-weight:750;line-height:1.18;margin:0;overflow-wrap:anywhere}
.pd-stage p,.pd-list,.pd-stage li{font-size:32px;line-height:1.3;margin:0;overflow-wrap:anywhere}
.pd-stage p{color:var(--text-2)}
.pd-list{list-style:none;padding:0;display:flex;flex-direction:column;gap:20px}
.pd-list li{position:relative;padding-left:28px}
.pd-list li::before{content:'';position:absolute;left:0;top:.52em;width:10px;height:10px;border-radius:50%;background:var(--accent)}
/* Hero: a large typographic anchor balanced by abstract light, not a fake product image. */
.pd-cover{justify-content:center;background:radial-gradient(ellipse at 82% 48%,color-mix(in srgb,var(--accent-2) 30%,transparent),transparent 57%),radial-gradient(ellipse at 65% 80%,color-mix(in srgb,var(--accent) 18%,transparent),transparent 54%),var(--bg)}
.pd-cover::after{content:'';position:absolute;right:86px;top:170px;width:530px;height:530px;border-radius:50%;border:2px solid var(--border-strong);box-shadow:0 0 0 38px color-mix(in srgb,var(--accent) 7%,transparent),0 0 0 76px color-mix(in srgb,var(--accent-2) 4%,transparent);z-index:-1}
.pd-hero{width:100%;padding-right:420px;display:flex;flex-direction:column;gap:30px}
.pd-hero .h1{font-size:144px;line-height:1.04;font-weight:900;margin:0;letter-spacing:-.045em;overflow-wrap:anywhere}
.pd-hero.pd-long .h1{font-size:64px;line-height:1.13}
.pd-hero.pd-long .lede{font-size:44px}
.pd-hero .lede{font-size:52px;line-height:1.24;font-weight:450;margin:0;max-width:none;overflow-wrap:anywhere}
.pd-cover .pd-foot{font-size:26px;color:var(--text-2);margin:28px 0 0;border-top:2px solid var(--border-strong);padding-top:20px}
/* Bullet pages use an editorial numbered list; paired arguments use open columns. */
.pd-bullets .pd-list{gap:0;counter-reset:point}
.pd-bullets .pd-list li{counter-increment:point;display:grid;grid-template-columns:78px 1fr;align-items:start;gap:24px;padding:18px 0;border-bottom:1px solid var(--border);font-size:36px}
.pd-bullets .pd-list:has(li:nth-child(5)) li{font-size:32px;padding:12px 0}
.pd-bullets .pd-list li::before{content:counter(point,decimal-leading-zero);position:static;width:auto;height:auto;background:none;color:var(--accent);font-family:var(--font-mono);font-weight:700;font-size:32px}
.pd-two{flex:1;min-height:0;display:grid;grid-template-columns:1fr 1fr;gap:68px;align-items:stretch}
.pd-column{min-width:0;display:flex;flex-direction:column;justify-content:center;padding:24px 12px 24px 0;gap:32px}
.pd-column+.pd-column{border-left:2px solid var(--border-strong);padding-left:48px}
.pd-column h3{font-size:46px;color:var(--accent);border-bottom:3px solid var(--accent);padding-bottom:20px}
.pd-column+.pd-column h3{color:var(--accent-2);border-color:var(--accent-2)}
.pd-column .pd-list{gap:22px}
.pd-column .pd-brief li,.pd-comparison .pd-brief li{font-size:42px;line-height:1.32}
.pd-column .pd-brief,.pd-comparison .pd-brief{gap:28px}
.pd-two:has(li:nth-child(4)) .pd-column{gap:20px}
.pd-two:has(li:nth-child(4)) .pd-column h3{font-size:38px;padding-bottom:16px}
.pd-two:has(li:nth-child(4)) .pd-list{gap:16px}
.pd-two:has(li:nth-child(4)) .pd-list li{font-size:32px}
/* Comparison is deliberately directional, rather than two identical cards. */
.pd-comparison{display:grid;grid-template-columns:1fr 84px 1.16fr;gap:20px;align-items:stretch;flex:1;min-height:0}
.pd-before,.pd-after{display:flex;flex-direction:column;justify-content:center;gap:30px;padding:38px;min-width:0;border-radius:28px}
.pd-before{background:transparent;border-left:2px solid var(--border-strong);border-radius:0}
.pd-after{background:var(--grad-soft);border:2px solid var(--accent);box-shadow:var(--shadow)}
.pd-before h3,.pd-after h3{font-size:48px;line-height:1.2;margin:0 0 4px}
.pd-before h3{color:var(--text-2)}.pd-after h3{color:var(--accent)}
.pd-before .pd-list li::before{background:var(--text-3)}
.pd-compare-arrow{align-self:center;color:var(--accent);font-size:68px;font-weight:800;text-align:center}
/* Feature mosaic: a large primary tile, with compact supporting tiles. */
.pd-bento{display:grid;gap:22px;flex:1;min-height:0;grid-template-columns:repeat(3,minmax(0,1fr));grid-auto-rows:1fr}
.pd-bento[data-count='3']{grid-template-columns:1.2fr 1fr;grid-template-rows:repeat(2,minmax(0,1fr))}
.pd-bento[data-count='3']>article:first-child{grid-row:span 2}
.pd-bento[data-count='4']{grid-template-columns:1.25fr 1fr;grid-template-rows:repeat(2,minmax(0,1fr))}
.pd-bento[data-count='5']{grid-template-rows:repeat(2,minmax(0,1fr))}
.pd-bento[data-count='6']{grid-template-columns:repeat(4,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr))}
.pd-tile{background:var(--surface-2);border:1px solid var(--border-strong);border-radius:24px;padding:26px 28px;display:flex;flex-direction:column;justify-content:center;gap:14px;min-width:0;min-height:0}
.pd-tile.pd-featured{order:-1;background:var(--grad-soft);border:2px solid var(--accent);box-shadow:var(--shadow)}
.pd-bento[data-count='5'] .pd-featured,.pd-bento[data-count='6'] .pd-featured{grid-column:span 2}
.pd-bento[data-count='6']>article:last-child{grid-column:span 2}
.pd-bento[data-count='6']:not(:has(.pd-featured))>article:first-child{grid-column:span 2}
.pd-bento[data-count='5']:not(:has(.pd-featured))>article:first-child{grid-column:span 2}
.pd-tile h3{font-size:38px;color:var(--text-1)}
.pd-tile.pd-featured h3{color:var(--accent)}
.pd-bento[data-count='3']>article:first-child h3{font-size:64px}
.pd-bento[data-count='3']>article:not(:first-child) h3{font-size:42px}
.pd-bento[data-count='3']>article:first-child p{font-size:44px}
.pd-bento[data-count='3'] .pd-tile.pd-brief:not(:first-child) p{font-size:36px}
.pd-tile .pd-icon{width:54px;height:54px;color:var(--accent);flex:none}
.pd-bento[data-count='3']>article:first-child .pd-icon{width:90px;height:90px;margin-bottom:22px}
.pd-bento[data-count='5'] .pd-tile,.pd-bento[data-count='6'] .pd-tile{padding:18px 20px;gap:10px}
.pd-bento[data-count='5'] .pd-icon,.pd-bento[data-count='6'] .pd-icon{width:38px;height:38px}
/* Process: numbered milestones with an unambiguous forward route. */
.pd-flow{display:grid;gap:30px 40px;flex:1;min-height:0;grid-template-columns:repeat(var(--cols),minmax(0,1fr));align-items:stretch}
.pd-flow.pd-many{grid-template-columns:repeat(3,minmax(0,1fr));grid-template-rows:repeat(2,minmax(0,1fr))}
.pd-flow .pd-step{display:flex;flex-direction:column;justify-content:center;gap:22px;padding:24px 20px;min-width:0;position:relative;border-top:3px solid var(--border-strong)}
.pd-flow:not(.pd-many) .pd-step{align-self:center;border-color:var(--accent);padding-top:34px;gap:26px}
.pd-flow:not(.pd-many) .pd-step.pd-brief p{font-size:38px}
.pd-flow:not(.pd-many) .pd-step h3{font-size:42px}
.pd-step-number{font-family:var(--font-mono);font-size:88px;font-weight:800;color:var(--accent);line-height:1}
.pd-step:not(:last-child)::after{content:'→';position:absolute;right:-34px;top:40%;font-size:40px;font-weight:800;color:var(--accent)}
.pd-flow.pd-many .pd-step{padding:14px 18px;gap:10px}
.pd-flow.pd-many .pd-step-number{font-size:46px}
.pd-flow.pd-many .pd-step:nth-child(3)::after{content:'↓';top:auto;bottom:-30px;right:12px}
.pd-flow.pd-many .pd-step:nth-child(4){grid-column:3;grid-row:2}
.pd-flow.pd-many .pd-step:nth-child(5){grid-column:2;grid-row:2}
.pd-flow.pd-many .pd-step:nth-child(6){grid-column:1;grid-row:2}
.pd-flow.pd-many .pd-step:nth-child(n+4):not(:last-child)::after{content:'←';right:auto;left:-34px}
/* Metrics: numbers, not boxes, form the primary visual hierarchy. */
.pd-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:28px 72px;flex:1;min-height:0;align-items:stretch}
.pd-stat{min-width:0;border-top:2px solid var(--border-strong);padding:22px 0;display:flex;flex-direction:column;justify-content:center;gap:14px}
.pd-stat:nth-child(odd){border-color:var(--accent)}
.pd-stat:nth-child(even){border-color:var(--accent-2)}
.pd-metric{font-size:96px;font-weight:900;color:var(--accent);letter-spacing:-.05em;line-height:1.08;overflow-wrap:anywhere}
.pd-stat:nth-child(even) .pd-metric{color:var(--accent-2)}
.pd-metric.pd-long{font-size:64px}.pd-metric small{font-size:.5em;letter-spacing:0;font-weight:600}
.pd-stat p{font-size:34px}
/* Architecture: diagram occupies its own plane, with theme-aware row bands. */
.pd-architecture{flex:1;min-height:0;display:flex;align-items:center;justify-content:center}
.pd-architecture svg{width:100%;height:100%;overflow:visible}
.pd-arch-band{fill:var(--surface-2);stroke:var(--border);stroke-width:1}
.pd-arch-node rect{fill:var(--bg);stroke:var(--accent);stroke-width:2.5}
.pd-arch-node.pd-center rect{fill:var(--surface-2);stroke:var(--accent-2);stroke-width:4}
.pd-arch-label{font-family:var(--font-sans);font-size:32px;line-height:1.15;font-weight:650;color:var(--text-1);display:flex;flex-direction:column;justify-content:center;align-items:center;height:100%;text-align:center;overflow-wrap:anywhere;padding:8px}
.pd-arch-label small{font-size:24px;color:var(--text-2);font-weight:500;background:var(--surface-2);border-radius:5px;width:100%;margin-bottom:6px}
.pd-arch-group{font-size:32px;line-height:1.15;color:var(--text-2);font-weight:650;display:flex;align-items:center;height:100%;overflow-wrap:anywhere;padding:10px}
.pd-arch-edge{stroke:var(--accent);stroke-width:5;fill:none}
/* Data, evidence and transitions keep distinct silhouettes. */
.pd-chart{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;background:var(--surface-2);border:1px solid var(--border);border-radius:24px;padding:14px 18px}
.pd-chart svg{width:100%;height:100%;overflow:visible}
.pd-chart text{fill:var(--text-2);font-family:var(--font-sans)}
.pd-table{width:100%;border-collapse:collapse;font-size:32px;line-height:1.18;table-layout:fixed}
.pd-table th{background:var(--surface-2);color:var(--accent);text-align:left;padding:12px 14px;font-weight:750;border-bottom:3px solid var(--accent);overflow-wrap:anywhere}
.pd-table td{padding:12px 14px;border-bottom:1px solid var(--border);overflow-wrap:anywhere}
.pd-table tr:nth-child(even) td{background:var(--surface-2)}
.pd-takeaway{font-size:32px;font-weight:600;line-height:1.25;background:var(--grad-soft);border-left:5px solid var(--accent);padding:16px 22px;overflow-wrap:anywhere}
.pd-screenshot{display:grid;grid-template-columns:1.35fr 1fr;gap:44px;align-items:center;flex:1;min-height:0}
.pd-screenframe{background:var(--surface-2);border:2px solid var(--border-strong);border-radius:24px;padding:22px;min-width:0;display:flex;align-items:center;justify-content:center}
.pd-screenshot img{width:100%;max-height:520px;object-fit:contain;min-width:0}
.pd-section{justify-content:center;background:radial-gradient(ellipse at 85% 38%,color-mix(in srgb,var(--accent-2) 24%,transparent),transparent 65%),var(--bg)}
.pd-section .pd-section-number{font-size:180px;line-height:1;font-weight:900;letter-spacing:-.07em;color:var(--accent);margin:0 0 34px}
.pd-section .h1{font-size:88px;line-height:1.13;max-width:1320px;margin:0;overflow-wrap:anywhere}
.pd-quote .pd-stage{padding:40px 80px;gap:36px}
.pd-quote blockquote{position:relative;font-size:62px;line-height:1.22;margin:0;padding:0 0 0 54px;border-left:8px solid var(--accent);font-weight:750;overflow-wrap:anywhere}
.pd-quote blockquote::before{content:'“';position:absolute;left:-110px;top:-45px;color:var(--accent-2);font-size:110px;line-height:1}
.pd-quote .pd-attribution{font-size:32px;color:var(--text-2);padding-left:62px}
.pd-closing .pd-stage{background:var(--grad-soft);border:1px solid var(--border-strong);border-radius:32px;padding:48px 60px}
.pd-steps{list-style:none;margin:0;padding:0;counter-reset:pd;display:flex;flex-direction:column;gap:26px}
.pd-steps li{counter-increment:pd;display:flex;align-items:center;gap:32px;font-size:36px;line-height:1.25}
.pd-steps.pd-brief li{font-size:44px}
.pd-steps.pd-brief{gap:36px}
.pd-steps li::before{content:counter(pd,decimal-leading-zero);flex:0 0 82px;height:82px;border:2px solid var(--accent);border-radius:50%;color:var(--accent);display:flex;align-items:center;justify-content:center;font-weight:800;font-size:34px}
@page{size:1600px 900px;margin:0}
@media print{#pd-tip{display:none}html,body{width:1600px;height:auto;overflow:visible;display:block}.deck{width:1600px;height:auto;zoom:1;overflow:visible}
  .slide{position:relative;inset:auto;width:1600px;height:900px!important;break-after:page;print-color-adjust:exact;-webkit-print-color-adjust:exact}.notes{display:none!important}}
body.pd-check{display:block;height:auto;overflow:visible}
body.pd-check .deck{width:1600px;height:auto;zoom:1;overflow:visible}
body.pd-check .slide{position:relative;inset:auto;opacity:1;transform:none;width:1600px;height:900px}
"""

# Measures each slide at 1600x900 when opened with ?pd-check; the result is written into the DOM
# so a headless browser's --dump-dom can read it without any driver library.
CHECK_JS = """
(function(){
  if(!/[?&]pd-check/.test(location.search))return;
  document.body.classList.add('pd-check');
  var out=[];
  document.querySelectorAll('.deck > .slide').forEach(function(s,i){
    var box=s.getBoundingClientRect(),problems=[];
    s.querySelectorAll('*').forEach(function(el){
      if(el.closest('.notes'))return;
      var r=el.getBoundingClientRect();
      if(r.width===0||r.height===0)return;
      // Check the nearest owning content region as well as the slide. SVG
      // foreignObject clips its children, so their boxes must also fit it.
      var owner=el.parentElement.closest('.pd-stage,.pd-tile,.pd-step,.pd-stat,.pd-column,.pd-before,.pd-after,foreignObject');
      var inner=owner?owner.getBoundingClientRect():null;
      if(r.bottom>box.bottom+1||r.right>box.right+1||
        (inner&&(r.top<inner.top-1||r.bottom>inner.bottom+1||r.right>inner.right+1))){
        var t=(el.textContent||el.tagName).trim().slice(0,20);
        if(problems.indexOf(t)<0)problems.push(t);
      }
    });
    out.push({slide:i+1,overflow:problems.slice(0,3)});
  });
  document.body.setAttribute('data-pd-check',JSON.stringify(out));
})();
"""


# T cycles through every bundled pakco theme inside the single file (pakco's own T loads theme files
# from disk, which a self-contained deck does not have).
THEME_JS = """
(function(){
  var themes=__THEMES__,names=Object.keys(themes),el=document.getElementById('theme');
  var cur=names.indexOf(document.documentElement.getAttribute('data-theme'));
  var tip=document.createElement('div');tip.id='pd-tip';
  tip.style.cssText='position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:99;padding:8px 16px;'+
    'border-radius:8px;background:rgba(0,0,0,.72);color:#fff;font:14px sans-serif;opacity:0;transition:opacity .3s;pointer-events:none';
  document.body.appendChild(tip);
  document.addEventListener('keydown',function(e){
    if((e.key!=='t'&&e.key!=='T')||e.metaKey||e.ctrlKey||e.altKey)return;
    if(/INPUT|TEXTAREA|SELECT/.test((e.target&&e.target.tagName)||''))return;
    cur=(cur+1)%names.length;el.textContent=themes[names[cur]];
    document.documentElement.setAttribute('data-theme',names[cur]);
    tip.textContent='主题：'+names[cur]+'（'+(cur+1)+'/'+names.length+'）';tip.style.opacity=1;
    clearTimeout(tip._t);tip._t=setTimeout(function(){tip.style.opacity=0},1400);
  });
})();
"""


def _themes_json() -> str:
    themes = {
        p.stem: p.read_text(encoding="utf-8")
        for p in sorted((PAKCO_ASSETS / "themes").glob("*.css"))
    }
    # Keep "</style>" or "</script>" inside CSS from closing the surrounding script element.
    return json.dumps(themes, ensure_ascii=False).replace("</", "<\\/")


def _asset(relative: str) -> str:
    return (PAKCO_ASSETS / relative).read_text(encoding="utf-8")


def available_theme(key: str | None) -> str:
    if key and (PAKCO_ASSETS / "themes" / f"{key}.css").is_file():
        return key
    return DEFAULT_THEME


def _nice_max(value: float) -> float:
    if value <= 0:
        return 1.0
    exp = 10 ** math.floor(math.log10(value))
    for step in (1, 2, 2.5, 5, 10):
        if value <= step * exp:
            return step * exp
    return 10 * exp


def _fmt(v: float, unit: str) -> str:
    text = f"{v:g}"
    return f"{text}{escape(unit)}"


def _legend(series_names: list[str], x: float, y: float) -> str:
    parts = []
    for i, name in enumerate(series_names):
        cx = x + i * 220
        parts.append(
            f'<rect x="{cx}" y="{y - 14}" width="16" height="16" rx="3" style="fill:{SERIES_COLORS[i % 4]}"/>'
            f'<text x="{cx + 24}" y="{y}" font-size="20">{escape(name)}</text>'
        )
    return "".join(parts)


def chart_svg(chart: Chart) -> str:
    w, h = 1400, 560
    if chart.type == "pie":
        return _pie_svg(chart, w, h)
    left, right, top, bottom = 80, 20, 30, 110
    plot_w, plot_h = w - left - right, h - top - bottom
    top_value = _nice_max(max(max(s.values) for s in chart.series))
    parts = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="chart">']
    for k in range(6):
        val = top_value * k / 5
        y = top + plot_h - plot_h * k / 5
        parts.append(
            f'<line x1="{left}" x2="{w - right}" y1="{y:.1f}" y2="{y:.1f}" style="stroke:var(--border)"/>'
        )
        parts.append(
            f'<text x="{left - 12}" y="{y + 6:.1f}" font-size="16" text-anchor="end">{_fmt(val, chart.unit)}</text>'
        )
    n = len(chart.categories)
    band = plot_w / n
    for i, cat in enumerate(chart.categories):
        cx = left + band * (i + 0.5)
        parts.append(
            f'<text x="{cx:.1f}" y="{top + plot_h + 34}" font-size="20" text-anchor="middle">{escape(cat)}</text>'
        )
    if chart.type == "bar":
        group = band * 0.7
        bar_w = group / len(chart.series)
        for si, s in enumerate(chart.series):
            for i, v in enumerate(s.values):
                bh = plot_h * v / top_value
                x = left + band * i + (band - group) / 2 + bar_w * si
                y = top + plot_h - bh
                parts.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w * 0.92:.1f}" height="{bh:.1f}" rx="3" style="fill:{SERIES_COLORS[si % 4]}"/>'
                    f'<text x="{x + bar_w * 0.46:.1f}" y="{y - 8:.1f}" font-size="16" text-anchor="middle">{_fmt(v, chart.unit)}</text>'
                )
    else:
        for si, s in enumerate(chart.series):
            pts = [
                (left + band * (i + 0.5), top + plot_h - plot_h * v / top_value)
                for i, v in enumerate(s.values)
            ]
            color = SERIES_COLORS[si % 4]
            path = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            parts.append(
                f'<polyline points="{path}" style="fill:none;stroke:{color};stroke-width:4"/>'
            )
            for (x, y), v in zip(pts, s.values, strict=True):
                parts.append(
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" style="fill:{color}"/>'
                    f'<text x="{x:.1f}" y="{y - 16:.1f}" font-size="16" text-anchor="middle">{_fmt(v, chart.unit)}</text>'
                )
    if len(chart.series) > 1:
        legend_w = 220 * len(chart.series)
        parts.append(_legend([s.name for s in chart.series], (w - legend_w) / 2, h - 24))
    parts.append("</svg>")
    return "".join(parts)


def _pie_svg(chart: Chart, w: int, h: int) -> str:
    values = chart.series[0].values
    total = sum(values) or 1.0
    cx, cy, r = 360, h / 2, 230
    colors = [*SERIES_COLORS, "var(--good)", "var(--warn)"]
    parts = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="chart">']
    angle = -math.pi / 2
    for i, v in enumerate(values):
        sweep = 2 * math.pi * v / total
        x1, y1 = cx + r * math.cos(angle), cy + r * math.sin(angle)
        x2, y2 = cx + r * math.cos(angle + sweep), cy + r * math.sin(angle + sweep)
        large = 1 if sweep > math.pi else 0
        color = colors[i % len(colors)]
        if len(values) == 1:
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" style="fill:{color}"/>')
        else:
            parts.append(
                f'<path d="M{cx},{cy} L{x1:.1f},{y1:.1f} A{r},{r} 0 {large} 1 {x2:.1f},{y2:.1f} Z" style="fill:{color};stroke:var(--bg);stroke-width:3"/>'
            )
        ly = 120 + i * 48
        parts.append(
            f'<rect x="700" y="{ly - 18}" width="22" height="22" rx="4" style="fill:{color}"/>'
            f'<text x="736" y="{ly}" font-size="24">{escape(chart.categories[i])}　{v / total:.0%}</text>'
        )
        angle += sweep
    parts.append("</svg>")
    return "".join(parts)


def _list(items: list[str], cls: str = "pd-list") -> str:
    brief = " pd-brief" if len(items) <= 3 and all(len(t) <= 28 for t in items) else ""
    return f'<ul class="{cls}{brief}">' + "".join(f"<li>{escape(t)}</li>" for t in items) + "</ul>"


def _feature_icon(name: str | None) -> str:
    # Original geometric symbols, matching the six semantic icon names.
    paths = {
        "browser": '<rect x="5" y="8" width="54" height="48" rx="6"/><path d="M5 20h54 M12 14h2 M19 14h2"/>',
        "code": '<path d="M23 15 6 32l17 17 M41 15l17 17-17 17 M36 10 28 54"/>',
        "shield": '<path d="M32 5 56 14v18c0 13-12 23-24 28C20 55 8 45 8 32V14z M21 32l8 8 15-16"/>',
        "layers": '<path d="m32 5 27 15-27 15L5 20z M5 32l27 15 27-15 M5 44l27 15 27-15"/>',
        "workflow": '<rect x="5" y="5" width="20" height="20" rx="4"/><rect x="39" y="5" width="20" height="20" rx="4"/><rect x="22" y="39" width="20" height="20" rx="4"/><path d="M25 15h14 M49 25v7H32v7"/>',
        "file": '<path d="M12 5h27l13 13v41H12z M39 5v13h13 M21 30h22 M21 40h22 M21 50h16"/>',
    }
    if not name:
        return ""
    return f'<svg class="pd-icon" viewBox="0 0 64 64" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">{paths[name]}</svg>'


def _architecture_svg(s: ArchitectureSlide, index: int) -> str:
    # Same placement order and connection-site rules as the native PPTX. The
    # Web diagram uses its own 1440×620 content plane and larger text boxes.
    w, h = 1440, 620
    boxes: dict[str, tuple[float, float, float, float]] = {}
    bands = []
    if s.arrangement == "layered":
        groups = list(dict.fromkeys(n.group for n in s.nodes))
        label_w, gap, margin = 200, 54, 16
        area = w - 2 * margin - label_w - gap
        row_h = h / len(groups)
        for i, group in enumerate(groups):
            nodes = [n for n in s.nodes if n.group == group]
            nw = min(370, (area - (len(nodes) - 1) * gap) / len(nodes))
            nh = min(168, row_h - 34)
            y = i * row_h + (row_h - nh) / 2
            x = margin + label_w + gap + (area - len(nodes) * nw - (len(nodes) - 1) * gap) / 2
            bands.append(
                f'<g data-group="{escape(group or "", quote=True)}"><rect class="pd-arch-band" x="0" y="{i * row_h + 5:.3f}" width="{w}" height="{row_h - 10:.3f}" rx="16"/><foreignObject x="{margin}" y="{i * row_h + 5:.3f}" width="{label_w}" height="{row_h - 10:.3f}"><div xmlns="http://www.w3.org/1999/xhtml" class="pd-arch-group"><span>{escape(group or "")}</span></div></foreignObject></g>'
            )
            for j, node in enumerate(nodes):
                boxes[node.id] = (x + j * (nw + gap), y, nw, nh)
    else:
        nw, nh, cx, cy = 300, 164, w / 2, h / 2
        boxes[s.center or ""] = (cx - nw / 2, cy - nh / 2, nw, nh)
        outer = [n for n in s.nodes if n.id != s.center]
        for i, node in enumerate(outer):
            theta = -math.pi / 2 + i * 2 * math.pi / len(outer)
            boxes[node.id] = (
                cx + math.cos(theta) * 514 - nw / 2,
                cy + math.sin(theta) * 218 - nh / 2,
                nw,
                nh,
            )

    def site(
        box: tuple[float, float, float, float], target: tuple[float, float, float, float]
    ) -> int:
        x, y, bw, bh = box
        tx, ty, tw, th = target
        dx, dy = tx + tw / 2 - x - bw / 2, ty + th / 2 - y - bh / 2
        if abs(dx) / (bw + tw) > abs(dy) / (bh + th):
            return 3 if dx > 0 else 1
        return 2 if dy > 0 else 0

    def point(box: tuple[float, float, float, float], side: int) -> tuple[float, float]:
        x, y, bw, bh = box
        return ((x + bw / 2, y), (x, y + bh / 2), (x + bw / 2, y + bh), (x + bw, y + bh / 2))[side]

    marker = f"pd-arrow-{index}"
    parts = [
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(s.title, quote=True)}" xmlns="http://www.w3.org/2000/svg"><defs><marker id="{marker}" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="16" markerHeight="16" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0 L12 6 L0 12 Z" fill="var(--accent)"/></marker></defs>',
        *bands,
    ]
    for edge in s.edges:
        a, b = boxes[edge.source], boxes[edge.target]
        if s.arrangement == "layered":
            if a[1] != b[1]:
                si, ei = (2, 0) if a[1] < b[1] else (0, 2)
            else:
                si, ei = (3, 1) if a[0] < b[0] else (1, 3)
        else:
            si, ei = site(a, b), site(b, a)
        x1, y1 = point(a, si)
        x2, y2 = point(b, ei)
        parts.append(
            f'<line class="pd-arch-edge" data-source="{edge.source}" data-target="{edge.target}" x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" marker-end="url(#{marker})"/>'
        )
    for node in s.nodes:
        x, y, nw, nh = boxes[node.id]
        cls = "pd-arch-node pd-center" if node.id == s.center else "pd-arch-node"
        group = (
            f"<small>{escape(node.group)}</small>"
            if s.arrangement == "radial" and node.group
            else ""
        )
        parts.append(
            f'<g class="{cls}" data-node="{node.id}" data-group="{escape(node.group or "", quote=True)}"><rect x="{x:.3f}" y="{y:.3f}" width="{nw:.3f}" height="{nh:.3f}" rx="20"/><foreignObject x="{x:.3f}" y="{y:.3f}" width="{nw:.3f}" height="{nh:.3f}"><div xmlns="http://www.w3.org/1999/xhtml" class="pd-arch-label">{group}<span>{escape(node.label)}</span></div></foreignObject></g>'
        )
    return "".join(parts) + "</svg>"


def _slide_body(s: object, asset: dict | None = None, index: int = 1) -> tuple[str, str]:
    if isinstance(s, CoverSlide):
        long = " pd-long" if len(s.title) > 14 else ""
        body = f'<div class="pd-hero{long}"><h1 class="h1">{escape(s.title)}</h1>'
        if s.subtitle:
            body += f'<p class="lede">{escape(s.subtitle)}</p>'
        if s.footnote:
            body += f'<p class="pd-foot">{escape(s.footnote)}</p>'
        return "pd-cover", body + "</div>"
    head = f'<h2 class="pd-title">{escape(s.title)}</h2><div class="pd-rule"></div>'  # type: ignore[attr-defined]

    def stage(content: str) -> str:
        return head + f'<div class="pd-stage">{content}</div>'

    if isinstance(s, BulletsSlide):
        return "pd-bullets", stage(_list(s.bullets))
    if isinstance(s, TwoColumnSlide):
        cols = "".join(
            f'<article class="pd-column"><h3>{escape(c.heading)}</h3>{_list(c.bullets)}</article>'
            for c in (s.left, s.right)
        )
        return "pd-two-slide", stage(f'<div class="pd-two">{cols}</div>')
    if isinstance(s, ChartSlide):
        body = f'<div class="pd-chart">{chart_svg(s.chart)}</div>'
        if s.takeaway:
            body += f'<div class="pd-takeaway">{escape(s.takeaway)}</div>'
        return "pd-chart-slide", stage(body)
    if isinstance(s, TableSlide):
        rows = "".join(
            "<tr>" + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for r in s.table.rows
        )
        header = "".join(f"<th>{escape(h)}</th>" for h in s.table.header)
        body = (
            f'<table class="pd-table"><thead><tr>{header}</tr></thead><tbody>{rows}</tbody></table>'
        )
        if s.takeaway:
            body += f'<div class="pd-takeaway">{escape(s.takeaway)}</div>'
        return "pd-table-slide", stage(body)
    if isinstance(s, ClosingSlide):
        steps = "".join(f"<li><span>{escape(t)}</span></li>" for t in s.items)
        brief = " pd-brief" if len(s.items) <= 3 and all(len(t) <= 28 for t in s.items) else ""
        return "pd-closing", stage(f'<ol class="pd-steps{brief}">{steps}</ol>')
    if isinstance(s, MetricsSlide):
        cards = "".join(
            f'<article class="pd-stat"><div class="pd-metric{" pd-long" if len(m.value) > 8 else ""}">{escape(m.value)} <small>{escape(m.unit)}</small></div><p>{escape(m.label)}</p></article>'
            for m in s.metrics
        )
        return "pd-metrics-slide", stage(f'<div class="pd-metrics">{cards}</div>')
    if isinstance(s, BentoSlide):
        ordered = sorted(s.cards, key=lambda c: not c.featured)
        cards = "".join(
            f'<article class="pd-tile{" pd-featured" if c.featured else ""}{" pd-brief" if len(c.description) <= 36 else ""}">{_feature_icon(c.icon)}<h3>{escape(c.heading)}</h3><p>{escape(c.description)}</p></article>'
            for c in ordered
        )
        return "pd-bento-slide", stage(
            f'<div class="pd-bento" data-count="{len(s.cards)}">{cards}</div>'
        )
    if isinstance(s, ProcessSlide):
        n = len(s.steps)
        cards = "".join(
            f'<article class="pd-step{" pd-brief" if len(a.description) <= 28 else ""}"><div class="pd-step-number">{i:02d}</div><h3>{escape(a.heading)}</h3><p>{escape(a.description)}</p></article>'
            for i, a in enumerate(s.steps, 1)
        )
        return "pd-process-slide", stage(
            f'<div class="pd-flow{" pd-many" if n > 4 else ""}" style="--cols:{min(n, 4)}">{cards}</div>'
        )
    if isinstance(s, ComparisonSlide):
        body = f'<article class="pd-before"><h3>{escape(s.before.heading)}</h3>{_list(s.before.bullets)}</article><div class="pd-compare-arrow" aria-hidden="true">→</div><article class="pd-after"><h3>{escape(s.after.heading)}</h3>{_list(s.after.bullets)}</article>'
        return "pd-comparison-slide", stage(f'<div class="pd-comparison">{body}</div>')
    if isinstance(s, ArchitectureSlide):
        return "pd-architecture-slide", stage(
            f'<div class="pd-architecture">{_architecture_svg(s, index)}</div>'
        )
    if isinstance(s, ScreenshotSlide):
        if not asset:
            return "pd-bullets", stage(_list(s.bullets))
        image = f'<div class="pd-screenframe"><img src="data:{escape(asset["data"], quote=True)}" width="{asset["width"]}" height="{asset["height"]}" alt="{escape(s.title, quote=True)}"></div>'
        return "pd-screenshot-slide", stage(
            f'<div class="pd-screenshot">{image}{_list(s.bullets)}</div>'
        )
    if isinstance(s, SectionSlide):
        return (
            "pd-section",
            f'<p class="pd-section-number">{escape(s.number)}</p><h1 class="h1">{escape(s.title)}</h1>',
        )
    if isinstance(s, QuoteSlide):
        return "pd-quote", stage(
            f'<blockquote>{escape(s.quote)}</blockquote><p class="pd-attribution">{escape(s.attribution)}</p>'
        )
    raise ValueError(f"unsupported layout: {s!r}")


def build_html(
    spec: DeckSpec, theme_key: str | None, out_path: Path, assets: dict | None = None
) -> Path:
    theme = available_theme(theme_key)
    total = len(spec.slides)
    sections = []
    for i, s in enumerate(spec.slides, start=1):
        cls, body = _slide_body(s, (assets or {}).get(str(i - 1)), i)
        footer = (
            ""
            if isinstance(s, CoverSlide)
            else f'<div class="deck-footer"><span class="dim2">{escape(spec.title)}</span>'
            f'<span class="slide-number" data-current="{i}" data-total="{total}"></span></div>'
        )
        notes = f'<div class="notes">{escape(s.notes)}</div>' if s.notes else ""
        title = escape(getattr(s, "title", ""))
        sections.append(
            f'<section class="slide {cls}" data-title="{title}">{body}{footer}{notes}</section>'
        )
    html = f"""<!DOCTYPE html>
<html lang="{escape(spec.language)}" data-theme="{theme}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(spec.title)}</title>
<style>{_asset("base.css")}</style>
<style id="theme">{_asset(f"themes/{theme}.css")}</style>
<style>{ENGINE_CSS}</style>
</head>
<body>
<div class="deck">
{chr(10).join(sections)}
</div>
<script>{_asset("runtime.js")}</script>
<script>{CHECK_JS}</script>
<script>{THEME_JS.replace("__THEMES__", _themes_json())}</script>
</body></html>
"""
    out_path.write_text(html, encoding="utf-8")
    return out_path
