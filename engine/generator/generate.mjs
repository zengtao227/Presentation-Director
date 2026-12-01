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

// Small, original native geometric symbols; no external icon package or image dependencies.
function icon(slide, name, x, y, c) {
  const line = { color: c.accent, width: 1.8 }, o = { line, fill: {color:c.card,transparency:100} };
  const sh = (type, a,b,w,h) => slide.addShape(type,{x:x+a,y:y+b,w,h,...o});
  const ln = (a,b,d,e) => slide.addShape("line",{x:x+Math.min(a,d),y:y+Math.min(b,e),w:Math.abs(d-a),h:Math.abs(e-b),flipV:(d-a)*(e-b)<0,line});
  if (name === "browser") { sh("rect",0,0,.44,.35); ln(0,.09,.44,.09); }
  if (name === "code") { ln(.14,0,0,.17);ln(0,.17,.14,.34);ln(.30,0,.44,.17);ln(.44,.17,.30,.34); }
  if (name === "shield") { sh("pentagon",.02,0,.4,.38); ln(.12,.18,.2,.26);ln(.2,.26,.33,.1); }
  if (name === "layers") { sh("rect",0,0,.34,.23);sh("rect",.1,.1,.34,.23); }
  if (name === "workflow") { sh("rect",0,.02,.12,.12);sh("rect",.32,.02,.12,.12);sh("rect",.16,.23,.12,.12);ln(.12,.08,.32,.08);ln(.22,.08,.22,.23); }
  if (name === "file") { sh("rect",.04,0,.36,.39);ln(.12,.12,.32,.12);ln(.12,.23,.32,.23); }
}

function centeredText(slide, text, x,y,w,h,size,c,t,extra={}) {
  slide.addText(text,{...t,x,y,w,h,fontSize:size,margin:0,align:"center",valign:"middle",...extra});
}
function fitFont(text, preferred, minimum, w, h) {
  let size=preferred;
  while(size>minimum && lines(text,size,w)*size*1.36/72>h) size--;
  return size;
}
// Measure the heading and body as one compact group, within the existing card.
// The marker (icon or step number) participates in the group when present.
function cardTextGroup(heading, body, w, h, headingMax, bodyMax, markerH=0, bullets=false) {
  const gap=.22, spacing=9, bodyWidth=bullets?w-.25:w;
  const textHeight=(text,font,width)=>lines(text,font,width)*font*1.36/72+.04;
  const bodyHeight=font=>bullets
    ? (body.reduce((sum,item)=>sum+lines(item,font,bodyWidth)*font*1.36,0)+(body.length-1)*spacing)/72+.10
    : textHeight(body,font,bodyWidth);
  let headingFont=headingMax, bodyFont=bodyMax;
  let headingH=textHeight(heading,headingFont,w), bodyH=bodyHeight(bodyFont);
  // Reserve readable body text before expanding the title. For normal strings
  // fitFont selects the largest body size that fits the available height.
  while(headingFont>15 && markerH+headingH+gap+bodyHeight(15)>h) {
    headingFont--;headingH=textHeight(heading,headingFont,w);
  }
  const available=Math.max(.25,h-markerH-headingH-gap);
  if(!bullets) bodyFont=fitFont(body,bodyMax,15,bodyWidth,Math.max(.1,available-.04));
  while(bodyFont>15 && bodyHeight(bodyFont)>available) bodyFont--;
  bodyH=bodyHeight(bodyFont);
  // Keep the actual text frame within its card; render checks still reject overflow.
  bodyH=Math.min(bodyH,available);
  const total=markerH+headingH+gap+bodyH;
  return {headingFont,bodyFont,headingH,bodyH,gap,spacing,inset:Math.max(0,(h-total)/2)};
}

function nativeNode(slide, n, box, c,t) {
  const {x,y,w,h}=box;
  // Text and geometry live in one editable rectangular shape, not a separate overlay.
  slide.addText(n.label,{...t,x,y,w,h,shape:"rect",objectName:`PDNode_${n.id}`,
    fill:{color:c.card},line:{color:c.accent,width:1.3},fontSize:fitFont(n.label,c.column,15,w-.25,h-.18),
    bold:true,align:"center",valign:"middle",margin:[.06,.1,.06,.1]});
}
function connectionSite(a,b) {
  const dx=b.x+b.w/2-a.x-a.w/2,dy=b.y+b.h/2-a.y-a.h/2;
  if(Math.abs(dx)/(a.w+b.w)>Math.abs(dy)/(a.h+b.h)) return dx>0?3:1;
  return dy>0?2:0;
}
function sitePoint(b,i) { return [[b.x+b.w/2,b.y],[b.x,b.y+b.h/2],[b.x+b.w/2,b.y+b.h],[b.x+b.w,b.y+b.h/2]][i]; }
function nativeEdge(slide,e,boxes,c,arrangement) {
  const a=boxes.get(e.source),b=boxes.get(e.target);
  // Layered edges must stay in the row or column gap; radial keeps the distance heuristic.
  const [si,ei]=arrangement==="layered"
    ? (a.y!==b.y ? (a.y<b.y?[2,0]:[0,2]) : (a.x<b.x?[3,1]:[1,3]))
    : [connectionSite(a,b),connectionSite(b,a)];
  const [x1,y1]=sitePoint(a,si),[x2,y2]=sitePoint(b,ei);
  slide.addShape("line",{objectName:`PDEdge_${e.source}:${si}:${e.target}:${ei}`,x:Math.min(x1,x2),y:Math.min(y1,y2),
    w:Math.abs(x2-x1),h:Math.abs(y2-y1),flipH:x1>x2,flipV:y1>y2,line:{color:readableAccent(c.accent,c.bg,c.text),width:1.6,endArrowType:"triangle"}});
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
      return { headingFont, headingH, listH, groupH: .22 + headingH + .25 + listH };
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
      const headingY = y + inset + .22;
      slide.addText(col.heading, { ...t, fontFace: c.display, x: x + c.pad, y: headingY,
        w: textW, h: headingH, fontSize: headingFont, bold: true, color: headingColor, valign: "top", margin: 0 });
      const listY = headingY + headingH + .25;
      // Keep the editable text box inside the card; overly long content is rejected by rendered checks.
      slide.addText(bulletRuns(col.bullets, font, t, spacing),
        { x: x + c.pad, y: listY, w: textW, h: Math.max(.25, Math.min(listH, y + h - vpad - listY)), valign: "top", margin: 0 });
    });
  },

  metrics(slide,s,c,t) {
    addTitle(slide,s,c,t);
    const n=s.metrics.length, w=(c.width-(n-1)*c.gap)/n, h=3.75,y=2.34;
    s.metrics.forEach((m,i)=>{
      const x=c.m+i*(w+c.gap), a=i%2?c.accent2:c.accent;
      panel(slide,c,x,y,w,h);rule(slide,x+.18,y+.22,w-.36,.055,a);
      const val=m.value+(m.unit?` ${m.unit}`:"");
      centeredText(slide,val,x+.16,y+.62,w-.32,1.52,fitFont(val,Math.min(46,c.hero),22,w-.32,1.52),c,t,{bold:true,fontFace:c.display,color:readableAccent(a,c.card,c.text)});
      centeredText(slide,m.label,x+.18,y+2.25,w-.36,1.08,fitFont(m.label,c.column,16,w-.36,1.08),c,t);
    });
  },
  bento(slide,s,c,t) {
    addTitle(slide,s,c,t);
    const cards=[...s.cards], featured=cards.find(a=>a.featured);
    const n=cards.length, g=c.gap, h=4.65, y=1.94;
    const draw=(a,x,yy,w,hh,hero=false)=>{
      panel(slide,c,x,yy,w,hh);
      if(hero) rule(slide,x,yy,.075,hh,c.accent);
      const pad=Math.min(.24,c.pad),hasIcon=!!a.icon;
      const tw=w-2*pad,markerH=hasIcon?.50:0;
      const group=cardTextGroup(a.heading,a.description,tw,hh-2*pad,hero && hh>3?c.title-3:c.column+1,hero?c.body:c.column,markerH);
      const start=yy+pad+group.inset,top=start+markerH;
      if(hasIcon) icon(slide,a.icon,x+pad,start,c);
      slide.addText(a.heading,{...t,x:x+pad,y:top,w:tw,h:group.headingH,fontSize:group.headingFont,bold:true,margin:0,valign:"top",color:readableAccent(c.accent,c.card,c.text)});
      slide.addText(a.description,{...t,x:x+pad,y:top+group.headingH+group.gap,w:tw,h:group.bodyH,fontSize:group.bodyFont,margin:0,valign:"top"});
    };
    // Featured three-card composition: wide focus plus two stacked supporting cards.
    if(featured && n===3){
      const fw=(c.width-g)*.54,rw=c.width-g-fw,rh=(h-g)/2;
      draw(featured,c.m,y,fw,h,true);cards.filter(a=>a!==featured).forEach((a,i)=>draw(a,c.m+fw+g,y+i*(rh+g),rw,rh));
    }else{
      const cols=n<=4?2:3, rows=Math.ceil(n/cols), rh=(h-(rows-1)*g)/rows;
      cards.forEach((a,i)=>{const row=Math.floor(i/cols),count=Math.min(cols,n-row*cols),w=(c.width-(count-1)*g)/count;
        draw(a,c.m+(i%cols)*(w+g),y+row*(rh+g),w,rh,!!a.featured);});
    }
  },
  process(slide,s,c,t) {
    addTitle(slide,s,c,t);
    const n=s.steps.length, cols=n<=4?n:3, rows=Math.ceil(n/cols),g=Math.max(.35,c.gap), w=(c.width-(cols-1)*g)/cols;
    const h=rows===1?3.95:2.18,y=rows===1?2.22:1.92;
    s.steps.forEach((a,i)=>{
      const row=Math.floor(i/cols),idx=i%cols,count=Math.min(cols,n-row*cols),x=c.m+(c.width-(count*w+(count-1)*g))/2+idx*(w+g),yy=y+row*(h+.30);
      panel(slide,c,x,yy,w,h);
      const tw=w-.36,pad=.12,markerH=.48;
      const group=cardTextGroup(a.heading,a.description,tw,h-2*pad,c.column+1,c.column,markerH);
      const start=yy+pad+group.inset,top=start+markerH;
      centeredText(slide,String(i+1).padStart(2,"0"),x+.15,start,.55,.43,19,c,t,{bold:true,color:readableAccent(c.accent,c.card,c.text)});
      centeredText(slide,a.heading,x+.18,top,tw,group.headingH,group.headingFont,c,t,{bold:true,valign:"top"});
      centeredText(slide,a.description,x+.18,top+group.headingH+group.gap,tw,group.bodyH,group.bodyFont,c,t,{valign:"top"});
      if(idx<count-1) slide.addShape("line",{x:x+w+.04,y:yy+h/2,w:g-.08,h:0,line:{color:c.accent,width:2,endArrowType:"triangle"}});
    });
  },
  comparison(slide,s,c,t) {
    addTitle(slide,s,c,t);
    const gap=.70,w=(c.width-gap)/2,y=2.02,h=4.43;
    [s.before,s.after].forEach((a,i)=>{
      const x=c.m+i*(w+gap),col=i?c.accent:c.muted;
      panel(slide,c,x,y,w,h);rule(slide,x,y,w,.10,col);
      const tw=w-.60,pad=.28;
      const group=cardTextGroup(a.heading,a.bullets,tw,h-2*pad,c.column+4,c.column,0,true);
      const top=y+pad+group.inset;
      centeredText(slide,a.heading,x+.30,top,tw,group.headingH,group.headingFont,c,t,{bold:true,color:readableAccent(col,c.card,c.text),valign:"top"});
      slide.addText(bulletRuns(a.bullets,group.bodyFont,t,group.spacing),{x:x+.30,y:top+group.headingH+group.gap,w:tw,h:group.bodyH,valign:"top",margin:0});
    });
    slide.addShape("chevron",{x:c.m+w+.18,y:3.72,w:.34,h:.60,fill:{color:c.accent},line:{color:c.accent,width:0}});
  },
  architecture(slide,s,c,t) {
    addTitle(slide,s,c,t);
    const boxes=new Map();
    if(s.arrangement==="radial"){
      const center=s.nodes.find(n=>n.id===s.center),outer=s.nodes.filter(n=>n!==center),cx=W/2,cy=4.24,w=Math.min(2.85,c.width/4),h=.82;
      boxes.set(center.id,{x:cx-w/2,y:cy-h/2,w,h});
      outer.forEach((n,i)=>{const theta=-Math.PI/2+i*2*Math.PI/outer.length;
        boxes.set(n.id,{x:cx+Math.cos(theta)*(c.width/2-w/2-.15)-w/2,y:cy+Math.sin(theta)*1.72-h/2,w,h});});
    }else{
      const groups=[...new Set(s.nodes.map(n=>n.group))],labelW=1.62,gap=.26, wArea=c.width-labelW-gap;
      const rowH=4.65/groups.length;
      groups.forEach((g,i)=>{
        const ns=s.nodes.filter(n=>n.group===g),w=Math.min(3.4,(wArea-(ns.length-1)*gap)/ns.length),h=Math.min(.88,rowH-.36),y=1.95+i*rowH+(rowH-h)/2;
        slide.addText(g,{...t,x:c.m,y,w:labelW,h,fontSize:fitFont(g,17,13,labelW,h),bold:true,valign:"middle",margin:0,color:c.muted});
        const x0=c.m+labelW+gap+(wArea-(ns.length*w+(ns.length-1)*gap))/2;
        ns.forEach((n,j)=>boxes.set(n.id,{x:x0+j*(w+gap),y,w,h}));
      });
    }
    // Insert edges first (behind nodes), then bind them to the actual shape IDs in OOXML.
    s.edges.forEach(e=>nativeEdge(slide,e,boxes,c,s.arrangement));s.nodes.forEach(n=>nativeNode(slide,n,boxes.get(n.id),c,t));
  },
  screenshot(slide,s,c,t,pres,asset) {
    if(!asset){layouts.bullets(slide,s,c,t);return;}
    addTitle(slide,s,c,t);
    const y=1.93,h=4.66,iw=c.width*.58,tw=c.width-iw-c.gap,x=c.m;
    panel(slide,c,x,y,iw,h);
    const scale=Math.min((iw-.28)/asset.width,(h-.28)/asset.height),w=asset.width*scale,ih=asset.height*scale;
    slide.addImage({data:asset.data,x:x+(iw-w)/2,y:y+(h-ih)/2,w,h:ih,altText:s.title});
    slide.addText(bulletRuns(s.bullets,c.column,t,14),{x:x+iw+c.gap,y,w:tw,h,valign:"middle",margin:0});
  },
  section(slide,s,c,t) {
    const x=c.m+.15,y=2.0;
    rule(slide,x,1.45,1.1,.07,c.accent);
    slide.addText(s.number,{...t,x,y,w:c.width-.3,h:1.12,fontSize:68,bold:true,margin:0,color:readableAccent(c.accent,c.bg,c.text)});
    slide.addText(s.title,{...t,x,y:3.3,w:c.width-.3,h:1.8,fontFace:c.display,fontSize:fitFont(s.title,c.hero,30,c.width-.3,1.8),bold:true,margin:0,valign:"middle"});
  },
  quote(slide,s,c,t) {
    addTitle(slide,s,c,t);
    const x=c.m+.65,w=c.width-1.30;
    rule(slide,x,2.10,.09,3.72,c.accent);
    slide.addText(s.quote,{...t,x:x+.43,y:2.20,w:w-.43,h:2.65,fontFace:c.display,fontSize:fitFont(s.quote,c.hero-4,27,w-.43,2.65),bold:true,margin:0,valign:"middle"});
    slide.addText(s.attribution,{...t,x:x+.43,y:5.08,w:w-.43,h:.75,fontSize:18,color:c.muted,margin:0,valign:"middle"});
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

// PptxGenJS 4.0.1 serializes a line as p:sp, not p:cxnSp. Bind only our named
// architecture edges; preserve the actual shape transform and line formatting.
function bindArchitectureEdges(xml) {
  const ids=new Map();
  for(const m of xml.matchAll(/<p:cNvPr id="(\d+)" name="PDNode_([A-Za-z][A-Za-z0-9_-]*)"/g)) ids.set(m[2],m[1]);
  return xml.replace(/<p:sp>[\s\S]*?<\/p:sp>/g,shape=>{
    const m=shape.match(/<p:cNvPr id="(\d+)" name="PDEdge_([A-Za-z][A-Za-z0-9_-]*):([0-3]):([A-Za-z][A-Za-z0-9_-]*):([0-3])"/);
    if(!m) return shape;
    const [,id,from,si,to,ei]=m, a=ids.get(from),b=ids.get(to),props=shape.match(/<p:spPr>[\s\S]*?<\/p:spPr>/)?.[0];
    if(!a||!b||!props) throw Error("Unresolved architecture connector");
    return `<p:cxnSp><p:nvCxnSpPr><p:cNvPr id="${id}" name="PDEdge_${from}:${si}:${to}:${ei}"/><p:cNvCxnSpPr><a:stCxn id="${a}" idx="${si}"/><a:endCxn id="${b}" idx="${ei}"/></p:cNvCxnSpPr><p:nvPr/></p:nvCxnSpPr>${props.replace('prst="line"','prst="straightConnector1"')}</p:cxnSp>`;
  });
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
  for (const name of Object.keys(pptx.files).filter(n => /^ppt\/(slides\/slide\d+|charts\/chart\d+)\.xml$/.test(n))) {
    let xml = await pptx.file(name).async("string");
    if(cjk) xml=xml.replace(/(<a:ea typeface=")[^"]*(")/g, `$1${cjk}$2`);
    if(name.startsWith("ppt/slides/") && xml.includes('name="PDEdge_')) xml=bindArchitectureEdges(xml);
    pptx.file(name,xml);
  }
  return pptx.generateAsync({ type: "nodebuffer", compression: "DEFLATE" });
}

export async function build(spec, outPath, design, assets={}) {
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
    layouts[s.layout](slide, s, c, t, pres, assets[String(i)]);
    if (s.layout !== "cover") addFooter(slide, spec.title, i + 1, total, c, t);
    if (s.notes) slide.addNotes(s.notes);
  });
  const raw = await pres.write({ outputType: "nodebuffer", compression: true });
  const label = spec.language.toLowerCase().startsWith("zh") ? "分类" : "Category";
  writeFileSync(outPath, await repairChartWorkbooks(raw, label, c.cjk));
}

if (import.meta.url === `file://${process.argv[1]}` || process.argv[1]?.endsWith("generate.mjs")) {
  const [specPath, outPath, designPath, assetsPath] = process.argv.slice(2);
  if (!specPath || !outPath) {
    console.error("usage: node generate.mjs <spec.json> <out.pptx>");
    process.exit(64);
  }
  await build(JSON.parse(readFileSync(specPath, "utf8")), outPath, designPath ? JSON.parse(readFileSync(designPath, "utf8")) : undefined, assetsPath ? JSON.parse(readFileSync(assetsPath, "utf8")) : {});
  console.log(outPath);
}
