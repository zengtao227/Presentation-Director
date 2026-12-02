from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from PIL import Image
from pydantic import ValidationError

from engine.core import Engine, EngineError
from engine.deck_spec import DeckSpec
from pptx import Presentation
from tests.test_engine_core import HAS_NODE, confirm_like_user

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "visual-upgrade"


def pressure():
    return json.loads((FIXTURES / "phase2-pressure.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "index,key",
    [(0, "metrics"), (1, "cards"), (2, "steps"), (4, "nodes"), (4, "edges"), (6, "bullets")],
)
def test_count_limits(index, key):
    data = pressure()
    values = data["slides"][index][key]
    # The legal layered pressure graph now contains 11 edges, not 12.
    values.extend(copy.deepcopy(values[0]) for _ in range(2 if key == "edges" else 1))
    with pytest.raises(ValidationError, match=r"too_long|at most"):
        DeckSpec.model_validate(data)


@pytest.mark.parametrize(
    "index,key",
    [(0, "metrics"), (1, "cards"), (2, "steps"), (4, "nodes"), (4, "edges"), (6, "bullets")],
)
def test_minimum_counts(index, key):
    data = pressure()
    data["slides"][index][key] = []
    with pytest.raises(ValidationError):
        DeckSpec.model_validate(data)


@pytest.mark.parametrize(
    "mutation",
    [
        lambda d: d["slides"][1]["cards"][1].update(featured=True),
        lambda d: d["slides"][4]["edges"][0].update(target="unknown"),
        lambda d: d["slides"][4]["edges"][0].update(target="n0"),
        lambda d: d["slides"][4]["nodes"][1].update(id="n0"),
        lambda d: d["slides"][4]["nodes"][0].update(x=1),
        lambda d: d["slides"][5].update(center="unknown"),
        lambda d: d["slides"][5]["edges"][0].update(source="n1"),
        lambda d: d["slides"][3]["before"]["bullets"].append("extra"),
        lambda d: d["slides"][0]["metrics"][0].update(value="x" * 13),
        lambda d: d["slides"][1]["cards"][0].update(icon="unknown"),
    ],
)
def test_invalid_semantic_input(mutation):
    data = pressure()
    mutation(data)
    with pytest.raises(ValidationError):
        DeckSpec.model_validate(data)


def test_screenshot_boundary_and_fallback(tmp_path):
    e = Engine(tmp_path / "ws")
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    image = allowed / "test.png"
    Image.new("RGB", (640, 360)).save(image)
    outside = tmp_path / "outside.png"
    Image.new("RGB", (640, 360)).save(outside)
    data = pressure()
    data["slides"][6]["image_path"] = str(image)
    spec = DeckSpec.model_validate(data)
    brief = {"sources": [{"path": str(allowed)}]}
    assets = e._screenshot_assets(spec, brief)
    assert (assets["6"]["width"], assets["6"]["height"]) == (640, 360)
    assert assets["6"]["data"].startswith("image/png;base64,")
    spec.slides[6].image_path = str(allowed / "missing.png")
    assert e._screenshot_assets(spec, brief) == {}
    spec.slides[6].image_path = str(image)
    image.write_text("not an image")
    assert e._screenshot_assets(spec, brief) == {}
    spec.slides[6].image_path = str(outside)
    with pytest.raises(EngineError, match="截图不在"):
        e._screenshot_assets(spec, brief)
    link = allowed / "link.png"
    try:
        link.symlink_to(outside)
    except OSError:
        return
    spec.slides[6].image_path = str(link)
    with pytest.raises(EngineError, match="截图不在"):
        e._screenshot_assets(spec, brief)


@pytest.mark.skipif(not HAS_NODE, reason="node or generator deps missing")
@pytest.mark.parametrize(
    "output_format,expected",
    [("pptx", {"pptx"}), ("html-revealjs", {"html"}), ("both", {"pptx", "html"})],
)
def test_generate_new_layouts(tmp_path, output_format, expected):
    e = Engine(tmp_path / "ws")
    image = tmp_path / "provided.png"
    Image.new("RGB", (640, 360)).save(image)
    task = e.start_task("Phase 2 fixture", sources=[str(image)])["task"]
    confirm_like_user(e, task, output_format)
    data = pressure()
    data["slides"][6]["image_path"] = str(image)
    bad = copy.deepcopy(data)
    bad["slides"][0]["metrics"].append(bad["slides"][0]["metrics"][0])
    with pytest.raises(EngineError, match="逐页内容格式不对"):
        e.generate(task, bad)
    assert e.status(task)["versions"] == []
    result = e.generate(task, data)
    assert expected == ({"pptx", "html"} & result.keys())
    if "html" in result:
        html = Path(result["html"]).read_text(encoding="utf-8")
        assert html.count('<section class="slide') == 9
        assert "data:image/png;base64," in html
        assert "Hub / 核心" in html and "模块 7" in html
    if "pptx" in result:
        prs = Presentation(result["pptx"])
        assert len(prs.slides) == 9
        for i in (4, 5):
            slide = prs.slides[i]
            nodes = {s.shape_id for s in slide.shapes if s.name.startswith("PDNode_")}
            edges = [s for s in slide.shapes if s.name.startswith("PDEdge_")]
            assert len(edges) == len(data["slides"][i]["edges"])
            for edge in edges:
                assert edge._element.tag.endswith("}cxnSp")
                for tag in ("stCxn", "endCxn"):
                    ids = edge._element.xpath(f".//a:{tag}/@id")
                    assert len(ids) == 1 and int(ids[0]) in nodes
        pictures = [s for s in prs.slides[6].shapes if s.shape_type == 13]
        assert (
            len(pictures) == 1 and abs(pictures[0].width / pictures[0].height - 640 / 360) < 0.001
        )


@pytest.mark.parametrize("source,target", [("n0", "n6"), ("n0", "n2")])
def test_layered_edges_reject_hidden_connections(source, target):
    data = pressure()
    data["slides"][4]["edges"].append({"source": source, "target": target})
    with pytest.raises(ValidationError, match=rf"{source}→{target}.*radial.*拆成两页"):
        DeckSpec.model_validate(data)


def test_layered_edges_follow_first_seen_groups_and_node_order():
    data = pressure()
    slide = data["slides"][4]
    # Nonalphabetical groups and interleaved nodes; renderer uses first occurrence.
    groups = {"Layer 1": "Z", "Layer 2": "A", "Layer 3": "M"}
    for node in slide["nodes"]:
        node["group"] = groups[node["group"]]
    nodes = slide["nodes"]
    slide["nodes"] = [nodes[i] for i in (0, 3, 6, 1, 4, 7, 2, 5)]
    slide["edges"] = [
        {"source": "n0", "target": "n3"},
        {"source": "n6", "target": "n4"},
        {"source": "n1", "target": "n0"},
        {"source": "n1", "target": "n2"},
    ]
    spec = DeckSpec.model_validate(data)
    assert len(spec.slides[4].edges) == 4
    assert len(spec.slides[4].nodes) == 8
    assert spec.slides[5].arrangement == "radial"


def _segment_enters_node(start, end, node):
    # Clip against the open rectangle interior in EMUs, using the actual PPTX
    # endpoints. One EMU inset excludes mere boundary contact.
    lo, hi = 0.0, 1.0
    for pos, delta, lower, upper in (
        (start[0], end[0] - start[0], node.left + 1, node.left + node.width - 1),
        (start[1], end[1] - start[1], node.top + 1, node.top + node.height - 1),
    ):
        if not delta:
            if not lower <= pos <= upper:
                return False
        else:
            a, b = sorted(((lower - pos) / delta, (upper - pos) / delta))
            lo, hi = max(lo, a), min(hi, b)
            if lo >= hi:
                return False
    return lo < hi


@pytest.mark.skipif(not HAS_NODE, reason="node or generator deps missing")
def test_layered_connection_sites_avoid_other_nodes(tmp_path):
    # All 32 directed cross-layer pairs, plus the 12 directed same-layer
    # adjacent pairs. Split into valid <=12-edge graphs to respect the schema.
    nodes = [
        {"id": f"{layer}{i}", "label": f"{layer}{i}", "group": layer}
        for layer in ("a", "b")
        for i in range(4)
    ]
    pairs = [
        (f"{a}{i}", f"{b}{j}", (2, 0) if a == "a" else (0, 2))
        for a, b in (("a", "b"), ("b", "a"))
        for i in range(4)
        for j in range(4)
    ] + [
        (f"{layer}{i}", f"{layer}{j}", (3, 1) if i < j else (1, 3))
        for layer in ("a", "b")
        for i in range(4)
        for j in range(4)
        if abs(i - j) == 1
    ]
    # Phase 3 rejects opposite edges in one graph. Keep all 44 directed
    # cases, but put opposite directions on separate slides.
    batches = [[p for p in pairs if p[0] < p[1]], [p for p in pairs if p[0] > p[1]]]
    slides = [
        {
            "layout": "architecture",
            "title": "Layered edge regression",
            "arrangement": "layered",
            "nodes": nodes,
            "edges": [{"source": a, "target": b} for a, b, _ in batch[i : i + 12]],
        }
        for batch in batches
        for i in range(0, len(batch), 12)
    ]
    spec = DeckSpec.model_validate(
        {"spec_version": "1", "title": "Edge regression", "slides": slides}
    )
    e = Engine(tmp_path / "ws")
    out = tmp_path / "deck"
    out.mkdir()
    design = next(
        c.design
        for c in e.pd.build_visual_candidates("Architecture", {})
        if c.key == "business-report"
    )
    e._build(spec, out, ("pptx",), design=design)
    prs = Presentation(out / "final.pptx")
    expected = {(a, b): sites for a, b, sites in pairs}
    observed = []
    failures = []
    for slide in prs.slides:
        shapes = {s.shape_id: s for s in slide.shapes if s.name.startswith("PDNode_")}
        for edge in (s for s in slide.shapes if s.name.startswith("PDEdge_")):
            assert edge._element.tag.endswith("}cxnSp")
            a, b = (int(edge._element.xpath(f".//a:{tag}/@id")[0]) for tag in ("stCxn", "endCxn"))
            sites = tuple(
                int(edge._element.xpath(f".//a:{tag}/@idx")[0]) for tag in ("stCxn", "endCxn")
            )
            pair = (shapes[a].name.removeprefix("PDNode_"), shapes[b].name.removeprefix("PDNode_"))
            if expected[pair] in ((3, 1), (1, 3)):
                assert edge.width / 914400 == pytest.approx(0.45, abs=0.001)

            # Read the line's actual transform, including its direction, rather
            # than calculating endpoints from the desired connection-site rule.
            xfrm = edge._element.xpath("./p:spPr/a:xfrm")[0]
            start = (
                edge.left + (edge.width if xfrm.get("flipH") == "1" else 0),
                edge.top + (edge.height if xfrm.get("flipV") == "1" else 0),
            )
            end = (
                edge.left + edge.width - (start[0] - edge.left),
                edge.top + edge.height - (start[1] - edge.top),
            )
            hits = [
                n.name
                for k, n in shapes.items()
                if k not in (a, b) and _segment_enters_node(start, end, n)
            ]
            observed.append(pair)
            if hits or sites != expected[pair]:
                failures.append((pair, sites, hits))
    assert len(observed) == len(pairs) and set(observed) == set(expected)
    assert not failures, failures


@pytest.mark.parametrize("index", [4, 5])
def test_reverse_architecture_edges_are_rejected(index):
    data = pressure()
    slide = data["slides"][index]
    first = slide["edges"][0]
    slide["edges"].append({"source": first["target"], "target": first["source"]})
    with pytest.raises(ValidationError, match=r"反向重复连线.*请合并成一条"):
        DeckSpec.model_validate(data)


def _assert_svg_architecture(slide, index):
    import xml.etree.ElementTree as ET
    from types import SimpleNamespace

    from engine.html_deck import _architecture_svg

    ns = {"s": "http://www.w3.org/2000/svg"}
    root = ET.fromstring(_architecture_svg(slide, index))
    nodes = {g.attrib["data-node"]: g for g in root.findall("s:g[@data-node]", ns)}
    assert set(nodes) == {n.id for n in slide.nodes}
    boxes = {}
    for node in slide.nodes:
        group = nodes[node.id]
        assert group.attrib["data-group"] == (node.group or "")
        assert node.label in "".join(group.itertext())
        rect = group.find("s:rect", ns)
        assert rect is not None and float(rect.attrib["rx"]) > 0
        boxes[node.id] = SimpleNamespace(
            **{
                k: float(rect.attrib[v])
                for k, v in (("left", "x"), ("top", "y"), ("width", "width"), ("height", "height"))
            }
        )
        if slide.arrangement == "radial" and node.group:
            assert node.group in "".join(group.itertext())
    if slide.arrangement == "layered":
        groups = [g for g in root.findall("s:g[@data-group]", ns) if "data-node" not in g.attrib]
        assert [g.attrib["data-group"] for g in groups] == list(
            dict.fromkeys(n.group for n in slide.nodes)
        )
        assert all(g.attrib["data-group"] in "".join(g.itertext()) for g in groups)
    edges = root.findall("s:line[@data-source]", ns)
    assert len(edges) == len(slide.edges)
    assert [(e.attrib["data-source"], e.attrib["data-target"]) for e in edges] == [
        (e.source, e.target) for e in slide.edges
    ]
    for edge in edges:
        a, b = edge.attrib["data-source"], edge.attrib["data-target"]
        start = (float(edge.attrib["x1"]), float(edge.attrib["y1"]))
        end = (float(edge.attrib["x2"]), float(edge.attrib["y2"]))
        assert edge.attrib["marker-end"] == f"url(#pd-arrow-{index})"
        assert not [
            k
            for k, box in boxes.items()
            if k not in (a, b) and _segment_enters_node(start, end, box)
        ]
        if slide.arrangement == "layered":
            first, second = boxes[a], boxes[b]
            if first.top != second.top:
                assert start[1] == pytest.approx(
                    first.top + (first.height if first.top < second.top else 0), abs=0.002
                )
                assert end[1] == pytest.approx(
                    second.top + (second.height if first.top > second.top else 0), abs=0.002
                )
            else:
                assert start[0] == pytest.approx(
                    first.left + (first.width if first.left < second.left else 0), abs=0.002
                )
                assert end[0] == pytest.approx(
                    second.left + (second.width if first.left > second.left else 0), abs=0.002
                )
    return len(edges)


def test_html_layered_svg_preserves_all_connections():
    from engine.deck_spec import ArchitectureSlide

    nodes = [
        {"id": f"{g}{i}", "label": f"节点 {g}{i}", "group": f"Layer {g}"}
        for g in "ab"
        for i in range(4)
    ]
    pairs = [
        (f"{a}{i}", f"{b}{j}")
        for a, b in (("a", "b"), ("b", "a"))
        for i in range(4)
        for j in range(4)
    ]
    pairs += [
        (f"{g}{i}", f"{g}{j}") for g in "ab" for i in range(4) for j in range(4) if abs(i - j) == 1
    ]
    total = 0
    for index, (a, b) in enumerate(pairs):
        slide = ArchitectureSlide(
            layout="architecture",
            title="Layered",
            arrangement="layered",
            nodes=nodes,
            edges=[{"source": a, "target": b}],
        )
        total += _assert_svg_architecture(slide, index + 1)
    assert total == 44
    assert (
        _assert_svg_architecture(ArchitectureSlide.model_validate(pressure()["slides"][4]), 45)
        == 11
    )


@pytest.mark.parametrize("outer_count", range(1, 7))
def test_html_radial_svg_preserves_all_connections(outer_count):
    from engine.deck_spec import ArchitectureSlide

    nodes = [{"id": "hub", "label": "中心", "group": "核心"}] + [
        {"id": f"n{i}", "label": f"服务 {i}", "group": "服务层"} for i in range(outer_count)
    ]
    edges = [
        {"source": "hub" if i % 2 else f"n{i}", "target": f"n{i}" if i % 2 else "hub"}
        for i in range(outer_count)
    ]
    slide = ArchitectureSlide(
        layout="architecture",
        title="Radial",
        arrangement="radial",
        center="hub",
        nodes=nodes,
        edges=edges,
    )
    assert _assert_svg_architecture(slide, 1) == outer_count


def test_html_check_reports_text_outside_card(tmp_path):
    from engine import render_check
    from engine.html_deck import build_html

    browser = render_check.find_browser()
    if browser is None:
        pytest.skip("no Chrome or Edge installed")
    description = (
        "让模型在授权范围内读取页面并执行操作，结果写回工作区，全程可审计可撤销的安全通道"[:40]
    )
    slides = [
        {
            "layout": "bento",
            "title": "浏览器侧边栏连接本机服务",
            "cards": [
                {
                    "heading": "本机执行与授权边界",
                    "description": text,
                    "icon": "code",
                    "featured": i == 0,
                }
                for i in range(6)
            ],
        }
        for text in ("在授权范围内执行。", description)
    ]
    spec = DeckSpec.model_validate(
        {"spec_version": "1", "title": "Card overflow", "slides": slides}
    )
    html = build_html(spec, "corporate-clean", tmp_path / "deck.html")
    report = render_check.check_html(html, "v1", 2, tmp_path / "profile")
    assert report.pages == 2
    assert not report.passed, report.issues
    assert report.issues and all("第 2 页" in issue for issue in report.issues), report.issues
