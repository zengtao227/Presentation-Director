// Builds an editable PPTX from a deck-spec v1 file that engine/deck_spec.py has already validated.
// Usage: node generate.mjs <spec.json> <out.pptx>
import { readFileSync, writeFileSync } from "node:fs";
import JSZip from "jszip";
import pptxgen from "pptxgenjs";

const W = 13.333;
const H = 7.5;
const hex = (c) => c.replace(/^#/, "").toUpperCase();

function mix(a, b, t) {
  const pa = [0, 2, 4].map((i) => parseInt(a.slice(i, i + 2), 16));
  const pb = [0, 2, 4].map((i) => parseInt(b.slice(i, i + 2), 16));
  return pa.map((v, i) => Math.round(v + (pb[i] - v) * t).toString(16).padStart(2, "0")).join("").toUpperCase();
}

function luminance(c) {
  return [0, 2, 4].map(i => parseInt(c.slice(i, i + 2), 16) / 255)
    .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
    .reduce((sum, v, i) => sum + v * [.2126, .7152, .0722][i], 0);
}
function contrast(a, b) {
  const x = luminance(a), y = luminance(b);
  return (Math.max(x, y) + .05) / (Math.min(x, y) + .05);
}
function onColor(bg) { return contrast(bg, "FFFFFF") >= contrast(bg, "0F172A") ? "FFFFFF" : "0F172A"; }
function readableAccent(accent, bg, text) { return contrast(accent, bg) >= 4.5 ? accent : text; }

// A contract is resolved by the confirmation engine, not supplied by the deck author.
// Standalone legacy deck-spec files still use their original theme.
function palette(theme, design = {}) {
  const bg = hex(theme.background), text = hex(theme.text);
  const m = design.margin ?? .65;
  return {
    bg, text, accent: hex(theme.accent), accent2: hex(theme.accent2),
    muted: mix(text, bg, .32),
    card: design.card ? hex(design.card) : mix(bg, text, .06),
    line: design.line ? hex(design.line) : mix(bg, text, .15),
    font: design.font_body ?? theme.font_face,
    display: design.font_display ?? theme.font_face,
    cjk: design.font_cjk,
    m, width: W - 2 * m, gap: design.gap ?? .34, pad: design.padding ?? .32,
    title: design.title_size ?? 30, hero: design.hero_size ?? 44,
    body: design.body_size ?? 23, column: design.column_size ?? 20,
    shape: design.card_shape ?? "rect", cardStyle: design.card_style ?? "filled",
    align: design.cover_align ?? "left", decoration: design.decoration ?? "bar",
  };
}

function base(c, lang) { return { fontFace: c.font, color: c.text, lang }; }

function panel(slide, c, x, y, w, h) {
  const outline = c.cardStyle === "outline";
  slide.addShape(c.shape, { x, y, w, h, rectRadius: .12,
    fill: { color: c.card }, line: { color: outline ? c.line : c.card, width: outline ? 1 : 0 } });
}
function rule(slide, x, y, w, h, color) {
  slide.addShape("rect", { x, y, w, h, fill: { color }, line: { color, width: 0 } });
}
function addTitle(slide, s, c, t) {
  const size = Math.min(c.title, s.title.length > 40 ? 27 : c.title);
  slide.addText(s.title, { ...t, fontFace: c.display, x: c.m, y: .36, w: c.width, h: 1.05,
    fontSize: size, bold: true, valign: "middle", margin: 0 });
  const wide = ["grid", "rule"].includes(c.decoration);
  rule(slide, c.m, 1.49, wide ? c.width : .94, wide ? .018 : .06, wide ? c.line : c.accent);
  if (wide) rule(slide, c.m, 1.49, .72, .045, c.accent);
}
function addFooter(slide, deckTitle, n, total, c, t) {
  rule(slide, c.m, 6.88, c.width, .012, c.line);
  slide.addText(deckTitle, { ...t, x: c.m, y: 6.99, w: c.width - 2, h: .31, fontSize: 10, color: c.muted, margin: 0 });
  slide.addText(`${n} / ${total}`, { ...t, x: W - c.m - 1.7, y: 6.99, w: 1.7, h: .31, fontSize: 10, color: c.muted, align: "right", margin: 0 });
}
function addTakeaway(slide, text, y, c, t) {
  if (!text) return;
  panel(slide, c, c.m, y, c.width, .68);
  rule(slide, c.m, y, .07, .68, c.accent);
  slide.addText(text, { ...t, x: c.m + .26, y: y + .035, w: c.width - .48, h: .61,
    fontSize: 16, bold: true, valign: "middle", margin: 0 });
}
function bulletRuns(items, fontSize, t, spaceAfter = 10) {
  return items.map((text, i) => ({ text, options: { ...t, fontSize,
    bullet: { indent: 18 }, paraSpaceAfter: i === items.length - 1 ? 0 : spaceAfter, breakLine: true } }));
}
function textUnits(text) {
  return [...text].reduce((n, ch) => n + (ch.codePointAt(0) >= 0x2e80 ? 1 : .56), 0);
}
function lineCapacity(font, width) { return Math.max(1, (width * 72 - 20) / font); }
function lines(text, font, width) {
  return Math.max(1, Math.ceil(textUnits(text) / lineCapacity(font, width)));
}
function orphanedCjk(text, font, width) {
  if (!/[\u3400-\u9fff]/u.test(text)) return false;
  const capacity = lineCapacity(font, width), units = textUnits(text);
  return units > capacity && units - (Math.ceil(units / capacity) - 1) * capacity <= 2;
}

function listSpacing(items, font, width, height) {
  const textH = items.reduce((n, item) => n + lines(item, font, width) * font * 1.22, 0);
  return Math.max(3, Math.min(20, (height * 72 - textH) / Math.max(1, items.length - 1) * .6));
}

const layouts = {
  cover(slide, s, c, t) {
    const centered = c.align === "center";
    const x = centered ? c.m + .3 : c.m + .28;
    const w = centered ? c.width - .6 : c.width - .55;
    // Native shapes only: no external image, font package or renderer-dependent effect.
    if (c.decoration === "grid") {
      for (let i = 0; i < 6; i++) rule(slide, W - c.m - .12 - i * .43, .6, .012, 1.65, c.line);
      for (let i = 0; i < 5; i++) rule(slide, W - c.m - 2.3, .6 + i * .4, 2.18, .012, c.line);
      rule(slide, c.m, .68, 1.2, .075, c.accent);
    } else if (c.decoration === "frame") {
      slide.addShape("roundRect", { x: c.m, y: .55, w: c.width, h: 6.35, fill: { color: c.bg, transparency: 100 }, line: { color: c.line, width: 1.2 } });
      rule(slide, W / 2 - .55, 1.32, 1.1, .065, c.accent);
    } else if (c.decoration === "hero") {
      rule(slide, c.m, .7, c.width, .04, c.line);
      rule(slide, centered ? W / 2 - .65 : x, 1.35, 1.3, .08, c.accent);
    } else if (c.decoration === "rule") {
      rule(slide, c.m, .68, c.width, .035, c.line);
      rule(slide, c.m, 6.82, c.width, .025, c.line);
    } else {
      rule(slide, 0, 0, .35, H, c.accent);
      rule(slide, x, 1.35, 1.2, .065, c.accent);
    }
    slide.addText(s.title, { ...t, fontFace: c.display, x, y: 2.05, w, h: 1.65,
      fontSize: s.title.length > 35 ? Math.min(c.hero, 38) : c.hero, bold: true,
      align: c.align, valign: "middle", margin: 0 });
    if (s.subtitle) slide.addText(s.subtitle, { ...t, x, y: 3.87, w, h: 1.02, fontSize: 21,
      color: c.muted, align: c.align, valign: "top", margin: 0 });
    if (s.footnote) slide.addText(s.footnote, { ...t, x, y: 6.25, w, h: .4, fontSize: 12,
      color: c.muted, align: c.align, margin: 0 });
  },

  bullets(slide, s, c, t) {
    addTitle(slide, s, c, t);
    const x = c.m + .1, y = 1.85, w = c.width - .2, h = 4.82;
    slide.addText(bulletRuns(s.bullets, c.body, t, listSpacing(s.bullets, c.body, w, h)),
      { x, y, w, h, valign: "middle", margin: 0 });
  },

  two_column(slide, s, c, t) {
    addTitle(slide, s, c, t);
    const colW = (c.width - c.gap) / 2, regionY = 1.82, regionH = 4.84;
    const cols = [s.left, s.right], textW = colW - 2 * c.pad;
    // Keep both columns consistent. Reduce at most two points for orphaned CJK
    // lines or dense content, then use slightly tighter vertical spacing if needed.
    let font = c.column, spacing = 9, vpad = c.pad;
    const measure = () => {
      const headingFont = font + 2;
      const headingH = Math.max(.42, ...cols.map(col => lines(col.heading, headingFont, textW) * headingFont * 1.32 / 72 + .06));
      const listH = Math.max(...cols.map(col =>
        (col.bullets.reduce((n, item) => n + lines(item, font, textW) * font * 1.32, 0)
          + (col.bullets.length - 1) * spacing) / 72 + .16));
      return { headingFont, headingH, listH, groupH: .14 + headingH + .25 + listH };
    };
    let metrics = measure();
    while (font > c.column - 2 && (metrics.groupH + 2 * vpad > regionH ||
      cols.some(col => col.bullets.some(item => orphanedCjk(item, font, textW))))) {
      font--;
      metrics = measure();
    }
    if (metrics.groupH + 2 * vpad > regionH) {
      spacing = 6;
      vpad = Math.min(vpad, .24);
      metrics = measure();
    }
    const { headingFont, headingH, listH, groupH } = metrics;
    const h = Math.min(regionH, Math.max(regionH * .60, groupH + 2 * vpad));
    const y = regionY + (regionH - h) / 2;
    const inset = Math.max(vpad, (h - groupH) / 2);
    cols.forEach((col, i) => {
      const x = c.m + i * (colW + c.gap), accent = i === 0 ? c.accent : c.accent2;
      panel(slide, c, x, y, colW, h);
      const headingColor = readableAccent(accent, c.card, c.text);
      rule(slide, x + c.pad, y + inset, .54, .055, accent);
      const headingY = y + inset + .14;
      slide.addText(col.heading, { ...t, fontFace: c.display, x: x + c.pad, y: headingY,
        w: textW, h: headingH, fontSize: headingFont, bold: true, color: headingColor, valign: "top", margin: 0 });
      const listY = headingY + headingH + .25;
      // Keep the editable text box inside the card; overly long content is rejected by rendered checks.
      slide.addText(bulletRuns(col.bullets, font, t, spacing),
        { x: x + c.pad, y: listY, w: textW, h: Math.max(.25, Math.min(listH, y + h - vpad - listY)), valign: "top", margin: 0 });
    });
  },

  chart(slide, s, c, t, pres) {
    addTitle(slide, s, c, t);
    const ch = s.chart;
    const data = ch.series.map((se) => ({ name: se.name, labels: ch.categories, values: se.values }));
    const type = { bar: pres.charts.BAR, line: pres.charts.LINE, pie: pres.charts.PIE }[ch.type];
    const fmt = ch.unit ? `0"${ch.unit.replace(/"/g, "")}"` : "General";
    const colors = [c.accent, c.accent2, c.muted, c.line];
    const opts = {
      x: c.m, y: 1.72, w: c.width, h: s.takeaway ? 4.20 : 4.95,
      chartColors: ch.type === "pie" ? [c.accent, c.accent2, c.muted, c.line, mix(c.accent, c.bg, .5), mix(c.accent2, c.bg, .5)] : colors,
      showLegend: ch.type === "pie" || ch.series.length > 1,
      legendPos: ch.type === "pie" ? "r" : "b",
      legendFontFace: c.font, legendFontSize: 14, legendColor: c.text,
      showValue: ch.type !== "pie", showPercent: ch.type === "pie",
      dataLabelFontFace: c.font, dataLabelFontSize: 12, dataLabelColor: c.text, dataLabelFormatCode: fmt,
      catAxisLabelFontFace: c.font, catAxisLabelFontSize: 14, catAxisLabelColor: c.text,
      valAxisLabelFontFace: c.font, valAxisLabelFontSize: 12, valAxisLabelColor: c.muted, valAxisLabelFormatCode: fmt,
      valGridLine: { color: c.line, size: .5 }, catGridLine: { style: "none" },
      barGrouping: "clustered", barGapWidthPct: 60,
      lineDataSymbol: "circle", lineDataSymbolSize: 8, lineSize: 3,
    };
    slide.addChart(type, data, opts);
    addTakeaway(slide, s.takeaway, 6.02, c, t);
  },

  table(slide, s, c, t) {
    addTitle(slide, s, c, t);
    const tb = s.table;
    const head = tb.header.map(h => ({ text: h, options: { ...t, bold: true, color: onColor(c.accent), fill: { color: c.accent } } }));
    const body = tb.rows.map((row, r) => row.map(cell => ({ text: cell, options: { ...t, fill: { color: r % 2 === 0 ? c.bg : c.card } } })));
    const region = s.takeaway ? 4.05 : 4.78;
    const rowH = Math.min(.92, region / (tb.rows.length + 1));
    const y = 1.82 + Math.max(0, (region - rowH * (tb.rows.length + 1)) / 2);
    slide.addTable([head, ...body], { x: c.m, y, w: c.width, h: rowH * (tb.rows.length + 1), rowH, fontSize: tb.header.length >= 5 ? 14 : 17,
      fontFace: c.font, valign: "middle", margin: [0, .12, 0, .12],
      border: { type: "solid", pt: .5, color: c.line }, autoPage: false });
    addTakeaway(slide, s.takeaway, 6.02, c, t);
  },

  closing(slide, s, c, t) {
    addTitle(slide, s, c, t);
    const rowH = Math.min(1.25, 4.78 / s.items.length), y0 = 1.84 + (4.78 - rowH * s.items.length) / 2;
    s.items.forEach((item, i) => {
      const y = y0 + i * rowH, iconY = y + (rowH - .54) / 2;
      slide.addShape(c.shape === "rect" ? "rect" : "ellipse", { x: c.m + .1, y: iconY, w: .54, h: .54, fill: { color: c.accent }, line: { color: c.accent } });
      slide.addText(String(i + 1), { ...t, x: c.m + .1, y: iconY, w: .54, h: .54, fontSize: 17,
        bold: true, color: onColor(c.accent), align: "center", valign: "middle", margin: 0 });
      slide.addText(item, { ...t, x: c.m + .92, y: y + .06, w: c.width - .92, h: rowH - .12,
        fontSize: c.body, valign: "middle", margin: 0 });
      if (i < s.items.length - 1) rule(slide, c.m + .92, y + rowH - .025, c.width - .92, .012, c.line);
    });
  },
};

// pptxgenjs 4.0.1 writes the chart's embedded workbook with a table range ending in a stray quote
// (ref="A1:C6'"), a header named "Column1" over an empty cell, and a table the sheet never lists.
// Excel then "repairs" the workbook on "Edit Data", which detaches it from the chart, so edits never
// reach the slide. Fix all three here.
const MINIMAL_STYLES =
  '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
  '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">' +
  '<fonts count="1"><font><sz val="11"/><name val="Calibri"/><family val="2"/></font></fonts>' +
  '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>' +
  '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>' +
  '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>' +
  '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>' +
  '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>' +
  '<dxfs count="0"/><tableStyles count="0" defaultTableStyle="TableStyleMedium2" defaultPivotStyle="PivotStyleLight16"/>' +
  "</styleSheet>";

// Single-level categories are written as multiLvlStrRef; PowerPoint itself writes strRef for these.
function singleLevelCategories(chartXml) {
  return chartXml.replace(
    /<c:multiLvlStrRef>\s*<c:f>([^<]*)<\/c:f>\s*<c:multiLvlStrCache>\s*(<c:ptCount val="\d+"\/>)\s*<c:lvl>([\s\S]*?)<\/c:lvl>\s*<\/c:multiLvlStrCache>\s*<\/c:multiLvlStrRef>/g,
    (_m, ref, count, points) => `<c:strRef><c:f>${ref}</c:f><c:strCache>${count}${points}</c:strCache></c:strRef>`,
  );
}

async function repairChartWorkbooks(pptxBuffer, firstColumnLabel, cjk) {
  const pptx = await JSZip.loadAsync(pptxBuffer);
  for (const chartName of Object.keys(pptx.files).filter((n) => /^ppt\/charts\/chart\d+\.xml$/.test(n))) {
    const xml = await pptx.file(chartName).async("string");
    if ((xml.match(/<c:lvl>/g) || []).length === (xml.match(/<c:multiLvlStrRef>/g) || []).length) {
      pptx.file(chartName, singleLevelCategories(xml));
    }
  }
  const workbooks = Object.keys(pptx.files).filter((n) => /^ppt\/embeddings\/[^/]+\.xlsx$/.test(n));
  for (const name of workbooks) {
    const book = await JSZip.loadAsync(await pptx.file(name).async("nodebuffer"));
    for (const tableName of Object.keys(book.files).filter((n) => /^xl\/tables\/table\d+\.xml$/.test(n))) {
      const xml = await book.file(tableName).async("string");
      book.file(
        tableName,
        xml
          .replace(/ref="([A-Z]+\d+:[A-Z]+\d+)'"/, 'ref="$1"')
          .replace('<tableColumn id="1" name="Column1"/>', `<tableColumn id="1" name="${firstColumnLabel}"/>`),
      );
    }
    // pptxgenjs ships a stylesheet with no cellXfs and a redefinition of built-in number format 0.
    book.file("xl/styles.xml", MINIMAL_STYLES);
    let sheet = await book.file("xl/worksheets/sheet1.xml").async("string");
    // The sheet's relationship points at the table but the sheet never lists it; Excel expects both.
    if (book.file("xl/tables/table1.xml") && !sheet.includes("<tableParts")) {
      sheet = sheet.replace("</worksheet>", '<tableParts count="1"><tablePart r:id="rId1"/></tableParts></worksheet>');
      book.file("xl/worksheets/sheet1.xml", sheet);
    }
    const a1 = sheet.match(/<c r="A1" t="s"><v>(\d+)<\/v><\/c>/);
    if (a1) {
      const sst = await book.file("xl/sharedStrings.xml").async("string");
      let index = -1;
      const fixed = sst.replace(/<si>[\s\S]*?<\/si>/g, (si) => {
        index += 1;
        return index === Number(a1[1]) ? `<si><t>${firstColumnLabel}</t></si>` : si;
      });
      book.file("xl/sharedStrings.xml", fixed);
    }
    pptx.file(name, await book.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  }
  // PptxGenJS uses the same fontFace for Latin and East Asian runs. Assign the
  // contract's separately resolved East Asian family in the generated OOXML.
  if (cjk) {
    for (const name of Object.keys(pptx.files).filter(n => /^ppt\/(slides\/slide\d+|charts\/chart\d+)\.xml$/.test(n))) {
      const xml = await pptx.file(name).async("string");
      pptx.file(name, xml.replace(/(<a:ea typeface=")[^"]*(")/g, `$1${cjk}$2`));
    }
  }
  return pptx.generateAsync({ type: "nodebuffer", compression: "DEFLATE" });
}

export async function build(spec, outPath, design) {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.title = spec.title;
  pres.lang = spec.language;
  const c = palette(spec.theme, design);
  const t = base(c, spec.language);
  const total = spec.slides.length;
  spec.slides.forEach((s, i) => {
    const slide = pres.addSlide();
    slide.background = { color: c.bg };
    layouts[s.layout](slide, s, c, t, pres);
    if (s.layout !== "cover") addFooter(slide, spec.title, i + 1, total, c, t);
    if (s.notes) slide.addNotes(s.notes);
  });
  const raw = await pres.write({ outputType: "nodebuffer", compression: true });
  const label = spec.language.toLowerCase().startsWith("zh") ? "分类" : "Category";
  writeFileSync(outPath, await repairChartWorkbooks(raw, label, c.cjk));
}

if (import.meta.url === `file://${process.argv[1]}` || process.argv[1]?.endsWith("generate.mjs")) {
  const [specPath, outPath, designPath] = process.argv.slice(2);
  if (!specPath || !outPath) {
    console.error("usage: node generate.mjs <spec.json> <out.pptx>");
    process.exit(64);
  }
  await build(JSON.parse(readFileSync(specPath, "utf8")), outPath, designPath ? JSON.parse(readFileSync(designPath, "utf8")) : undefined);
  console.log(outPath);
}
