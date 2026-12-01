"""deck-spec v1: the per-slide content the host model writes and the PPTX generator consumes.

The host model fills this from the user's material after the direction has been confirmed.
Limits keep each layout readable on a 16:9 slide; they are not security controls.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

Text = Annotated[str, Field(min_length=1, max_length=120)]
Title = Annotated[str, Field(min_length=1, max_length=60)]
Notes = Annotated[str, Field(max_length=2000)]
HexColor = Annotated[str, Field(pattern=r"^#?[0-9A-Fa-f]{6}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Theme(Strict):
    background: HexColor = "#f8fafc"
    text: HexColor = "#1e293b"
    accent: HexColor = "#0ea5e9"
    accent2: HexColor = "#10b981"
    font_face: Annotated[str, Field(min_length=1, max_length=60)] = "Microsoft YaHei"


class Column(Strict):
    heading: Title
    bullets: Annotated[list[Text], Field(min_length=1, max_length=5)]


class Series(Strict):
    name: Annotated[str, Field(min_length=1, max_length=40)]
    values: Annotated[list[float], Field(min_length=1, max_length=12)]


class Chart(Strict):
    type: Literal["bar", "line", "pie"]
    categories: Annotated[
        list[Annotated[str, Field(min_length=1, max_length=20)]], Field(min_length=1, max_length=12)
    ]
    series: Annotated[list[Series], Field(min_length=1, max_length=4)]
    unit: Annotated[str, Field(max_length=12)] = ""

    @model_validator(mode="after")
    def shape_matches(self) -> Chart:
        for s in self.series:
            if len(s.values) != len(self.categories):
                raise ValueError(
                    f"series '{s.name}' has {len(s.values)} values "
                    f"but there are {len(self.categories)} categories"
                )
        if self.type == "pie" and len(self.series) != 1:
            raise ValueError("a pie chart takes exactly one series")
        return self


Cell = Annotated[str, Field(max_length=40)]


class Table(Strict):
    header: Annotated[list[Cell], Field(min_length=1, max_length=6)]
    rows: Annotated[list[list[Cell]], Field(min_length=1, max_length=8)]

    @model_validator(mode="after")
    def rows_match_header(self) -> Table:
        for i, row in enumerate(self.rows, start=1):
            if len(row) != len(self.header):
                raise ValueError(
                    f"table row {i} has {len(row)} cells but the header has {len(self.header)}"
                )
        return self


class SlideBase(Strict):
    notes: Notes = ""


class CoverSlide(SlideBase):
    layout: Literal["cover"]
    title: Title
    subtitle: Annotated[str, Field(max_length=120)] = ""
    footnote: Annotated[str, Field(max_length=60)] = ""


class BulletsSlide(SlideBase):
    layout: Literal["bullets"]
    title: Title
    bullets: Annotated[list[Text], Field(min_length=1, max_length=6)]


class TwoColumnSlide(SlideBase):
    layout: Literal["two_column"]
    title: Title
    left: Column
    right: Column


class ChartSlide(SlideBase):
    layout: Literal["chart"]
    title: Title
    chart: Chart
    takeaway: Annotated[str, Field(max_length=80)] = ""


class TableSlide(SlideBase):
    layout: Literal["table"]
    title: Title
    table: Table
    takeaway: Annotated[str, Field(max_length=80)] = ""


class ClosingSlide(SlideBase):
    layout: Literal["closing"]
    title: Title
    items: Annotated[list[Text], Field(min_length=1, max_length=5)]


Short = Annotated[str, Field(min_length=1, max_length=28)]
Description = Annotated[str, Field(min_length=1, max_length=60)]
NodeId = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,23}$")]


class Metric(Strict):
    value: Annotated[str, Field(min_length=1, max_length=12)]
    unit: Annotated[str, Field(max_length=8)] = ""
    label: Description


class MetricsSlide(SlideBase):
    layout: Literal["metrics"]
    title: Title
    metrics: Annotated[list[Metric], Field(min_length=2, max_length=4)]


class BentoCard(Strict):
    heading: Short
    description: Description
    icon: Literal["browser", "code", "shield", "layers", "workflow", "file"] | None = None
    featured: bool = False


class BentoSlide(SlideBase):
    layout: Literal["bento"]
    title: Title
    cards: Annotated[list[BentoCard], Field(min_length=3, max_length=6)]

    @model_validator(mode="after")
    def one_featured(self) -> BentoSlide:
        if sum(c.featured for c in self.cards) > 1:
            raise ValueError("Bento 最多一张重点卡片")
        return self


class Step(Strict):
    heading: Short
    description: Description


class ProcessSlide(SlideBase):
    layout: Literal["process"]
    title: Title
    steps: Annotated[list[Step], Field(min_length=3, max_length=6)]


class ComparisonColumn(Strict):
    heading: Short
    bullets: Annotated[list[Description], Field(min_length=1, max_length=4)]


class ComparisonSlide(SlideBase):
    layout: Literal["comparison"]
    title: Title
    before: ComparisonColumn
    after: ComparisonColumn


class ArchitectureNode(Strict):
    id: NodeId
    label: Short
    group: Short | None = None


class ArchitectureEdge(Strict):
    source: NodeId
    target: NodeId


class ArchitectureSlide(SlideBase):
    layout: Literal["architecture"]
    title: Title
    arrangement: Literal["layered", "radial"]
    nodes: Annotated[list[ArchitectureNode], Field(min_length=2, max_length=8)]
    edges: Annotated[list[ArchitectureEdge], Field(min_length=1, max_length=12)]
    center: NodeId | None = None

    @model_validator(mode="after")
    def valid_graph(self) -> ArchitectureSlide:
        ids = {n.id for n in self.nodes}
        if len(ids) != len(self.nodes):
            raise ValueError("架构图节点 ID 不能重复")
        pairs = {(e.source, e.target) for e in self.edges}
        if len(pairs) != len(self.edges):
            raise ValueError("架构图连线不能重复")
        for e in self.edges:
            if e.source not in ids or e.target not in ids or e.source == e.target:
                raise ValueError("架构图连线必须引用两个不同的已有节点")
            if (e.target, e.source) in pairs:
                raise ValueError(f"架构图反向重复连线 {e.source}→{e.target} 与 {e.target}→{e.source}，请合并成一条")
        if self.arrangement == "radial":
            if self.center not in ids or len(self.nodes) > 7:
                raise ValueError("中心辐射图必须指定已有中心节点，最多 7 个节点")
            if any(self.center not in pair for pair in pairs):
                raise ValueError("中心辐射图的连线必须连接中心节点")
        else:
            if self.center is not None:
                raise ValueError("分层架构图不接受 center")
            if any(n.group is None for n in self.nodes):
                raise ValueError("分层架构图每个节点必须指定 group")
            # Match the renderer: layers follow first appearance, nodes keep input order.
            groups = list(dict.fromkeys(n.group for n in self.nodes))
            if len(groups) > 3 or any(sum(n.group == g for n in self.nodes) > 4 for g in groups):
                raise ValueError("分层架构图最多 3 层，每层最多 4 个节点")
            positions = {
                node.id: (layer, column)
                for layer, group in enumerate(groups)
                for column, node in enumerate(n for n in self.nodes if n.group == group)
            }
            for edge in self.edges:
                a, x = positions[edge.source]
                b, y = positions[edge.target]
                if abs(a - b) == 1 or (a == b and abs(x - y) == 1):
                    continue
                raise ValueError(
                    f"分层架构图连线 {edge.source}→{edge.target} 仅允许相邻层或同层相邻节点；"
                    "请改用 radial 或拆成两页"
                )
        return self


class ScreenshotSlide(SlideBase):
    layout: Literal["screenshot"]
    title: Title
    image_path: Annotated[str, Field(min_length=1, max_length=2048)] | None = None
    bullets: Annotated[list[Description], Field(min_length=2, max_length=4)]


class SectionSlide(SlideBase):
    layout: Literal["section"]
    title: Title
    number: Annotated[str, Field(min_length=1, max_length=8)]


class QuoteSlide(SlideBase):
    layout: Literal["quote"]
    title: Title
    quote: Annotated[str, Field(min_length=1, max_length=100)]
    attribution: Description


Slide = Annotated[
    CoverSlide | BulletsSlide | TwoColumnSlide | ChartSlide | TableSlide | ClosingSlide
    | MetricsSlide | BentoSlide | ProcessSlide | ComparisonSlide | ArchitectureSlide
    | ScreenshotSlide | SectionSlide | QuoteSlide,
    Field(discriminator="layout"),
]


class DeckSpec(Strict):
    spec_version: Literal["1"]
    title: Title
    language: Annotated[str, Field(min_length=2, max_length=16)] = "zh-CN"
    theme: Theme = Theme()
    slides: Annotated[list[Slide], Field(min_length=1, max_length=40)]

    @field_validator("slides")
    @classmethod
    def cover_only_first(cls, slides: list[object]) -> list[object]:
        for i, s in enumerate(slides):
            if i > 0 and isinstance(s, CoverSlide):
                raise ValueError(f"slide {i + 1}: a cover slide can only be the first slide")
        return slides


def load(path: Path) -> DeckSpec:
    return DeckSpec.model_validate_json(path.read_text(encoding="utf-8"))


def describe_errors(err: ValidationError) -> list[str]:
    lines: list[str] = []
    for e in err.errors():
        loc = ".".join(str(p) for p in e["loc"])
        lines.append(f"{loc}: {e['msg']}")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="deck-spec v1 tools")
    sub = parser.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="validate a deck-spec file and print the normalized JSON")
    v.add_argument("file", type=Path)
    s = sub.add_parser("schema", help="print the JSON Schema")
    s.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    if args.cmd == "schema":
        text = json.dumps(DeckSpec.model_json_schema(), ensure_ascii=False, indent=2) + "\n"
        if args.out:
            args.out.write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
        return 0

    try:
        spec = load(args.file)
    except ValidationError as err:
        for line in describe_errors(err):
            print(line, file=sys.stderr)
        return 2
    sys.stdout.write(spec.model_dump_json(indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
