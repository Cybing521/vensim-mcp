"""Deterministic Vensim-oriented stock-flow layout and simple link routing."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from typing import Iterable

from .model import ModelSpec


@dataclass
class Shape:
    key: str
    name: str
    kind: str
    x: float
    y: float
    width: float
    height: float
    object_id: int = 0
    attached_to: str | None = None

    @property
    def box(self) -> tuple[float, float, float, float]:
        return (
            self.x - self.width / 2,
            self.y - self.height / 2,
            self.x + self.width / 2,
            self.y + self.height / 2,
        )


@dataclass
class Route:
    source: str
    target: str
    kind: str
    control: tuple[float, float] | None = None
    polarity: str = ""


@dataclass
class Scene:
    width: int
    height: int
    title: str
    shapes: dict[str, Shape]
    routes: list[Route]


def _label_width(name: str, minimum: int = 60, maximum: int = 150) -> int:
    ascii_count = sum(ord(char) < 128 for char in name)
    wide_count = len(name) - ascii_count
    return max(minimum, min(maximum, 18 + ascii_count * 7 + wide_count * 13))


def _intersects_segment(box: tuple[float, float, float, float], points: Iterable[tuple[float, float]]) -> bool:
    x0, y0, x1, y1 = box
    margin = 12
    for x, y in points:
        if x0 - margin <= x <= x1 + margin and y0 - margin <= y <= y1 + margin:
            return True
    return False


def _quadratic_points(
    start: tuple[float, float], control: tuple[float, float], end: tuple[float, float]
) -> list[tuple[float, float]]:
    points = []
    for step in range(1, 12):
        t = step / 12
        x = (1 - t) ** 2 * start[0] + 2 * (1 - t) * t * control[0] + t**2 * end[0]
        y = (1 - t) ** 2 * start[1] + 2 * (1 - t) * t * control[1] + t**2 * end[1]
        points.append((x, y))
    return points


def _choose_control(source: Shape, target: Shape, obstacles: Iterable[Shape], slot: int) -> tuple[float, float]:
    start = (source.x, source.y)
    end = (target.x, target.y)
    dx, dy = end[0] - start[0], end[1] - start[1]
    distance = max(math.hypot(dx, dy), 1)
    normal = (-dy / distance, dx / distance)
    base = max(38, min(115, distance * 0.18))
    candidates = []
    for sign in (1, -1):
        amplitude = sign * (base + slot * 18)
        control = (
            (start[0] + end[0]) / 2 + normal[0] * amplitude,
            (start[1] + end[1]) / 2 + normal[1] * amplitude,
        )
        sample = _quadratic_points(start, control, end)
        collisions = sum(
            _intersects_segment(shape.box, sample)
            for shape in obstacles
            if shape.key not in {source.key, target.key}
        )
        edge_penalty = int(control[0] < 35 or control[1] < 65)
        candidates.append((collisions + edge_penalty, abs(amplitude), control))
    return min(candidates, key=lambda item: (item[0], item[1]))[2]


def build_scene(spec: ModelSpec) -> Scene:
    """Lay out a readable stock-flow spine with auxiliaries in two support lanes."""
    level_count = max(len(spec.levels), 1)
    width = max(780, 360 + level_count * 300)
    height = max(630, 530 + ((len(spec.variables) + 3) // 4) * 50)
    center_y = 315
    if len(spec.levels) == 1:
        level_x = {spec.levels[0].name: width / 2}
    else:
        left = 220
        usable = width - 440
        level_x = {
            level.name: left + (index * usable / max(level_count - 1, 1))
            for index, level in enumerate(spec.levels)
        }

    shapes: dict[str, Shape] = {}
    for level in spec.levels:
        shapes[level.name] = Shape(
            key=level.name,
            name=level.name,
            kind="level",
            x=level_x[level.name],
            y=center_y,
            width=max(125, _label_width(level.name)),
            height=54,
        )

    flow_gap = 165
    for flow in spec.flows:
        if flow.source and flow.target:
            source_x = level_x[flow.source]
            target_x = level_x[flow.target]
            x = (source_x + target_x) / 2
        elif flow.target:
            x = level_x[flow.target] - flow_gap
        else:
            x = level_x[flow.source or ""] + flow_gap
        valve_key = f"@valve:{flow.name}"
        cloud_key = f"@cloud:{flow.name}"
        label_key = flow.name
        shapes[valve_key] = Shape(valve_key, flow.name, "valve", x, center_y, 14, 18)
        shapes[label_key] = Shape(
            label_key,
            flow.name,
            "flow",
            x,
            center_y + 42,
            _label_width(flow.name, 70, 145),
            24,
            attached_to=valve_key,
        )
        if not flow.source:
            shapes[cloud_key] = Shape(cloud_key, "", "cloud", x - 130, center_y, 20, 16)
        elif not flow.target:
            shapes[cloud_key] = Shape(cloud_key, "", "cloud", x + 130, center_y, 20, 16)

    targets: dict[str, list[str]] = {variable.name: [] for variable in spec.variables}
    for link in spec.links:
        if link.source in targets:
            targets[link.source].append(link.target)

    variable_names = set(targets)

    @lru_cache(maxsize=None)
    def downstream_anchor(name: str, trail: tuple[str, ...] = ()) -> float:
        if name in trail:
            return width / 2
        positions = []
        for target in targets.get(name, []):
            if target in shapes:
                positions.append(shapes[target].x)
            elif target in variable_names:
                positions.append(downstream_anchor(target, (*trail, name)))
        return sum(positions) / len(positions) if positions else width / 2

    upper: list[tuple[float, str, str]] = []
    lower: list[tuple[float, str, str]] = []
    for index, variable in enumerate(spec.variables):
        anchor = downstream_anchor(variable.name)
        lane = upper if variable.kind == "constant" or index % 2 == 0 else lower
        lane.append((anchor, variable.name, variable.kind))

    def place_lane(items: list[tuple[float, str, str]], base_y: int, direction: int) -> None:
        ordered = sorted(items)
        occupied: dict[int, list[float]] = {}
        for index, (anchor, name, kind) in enumerate(ordered):
            chosen: tuple[int, float] | None = None
            for row in range(4):
                for offset in (0, 175, -175):
                    candidate = min(max(anchor + offset, 105), width - 105)
                    if all(abs(candidate - prior) >= 165 for prior in occupied.get(row, [])):
                        chosen = (row, candidate)
                        break
                if chosen:
                    break
            if chosen is None:
                row = index // 5
                column = index % 5
                chosen = (row, 105 + column * (width - 210) / 4)
            row, x = chosen
            occupied.setdefault(row, []).append(x)
            y = base_y + direction * row * 72
            shapes[name] = Shape(
                key=name,
                name=name,
                kind=kind,
                x=x,
                y=y,
                width=_label_width(name, 85, 155),
                height=38 if kind == "auxiliary" else 32,
            )

    place_lane(upper, 125, 1)
    place_lane(lower, 515, 1)

    routes: list[Route] = []
    for flow in spec.flows:
        valve_key = f"@valve:{flow.name}"
        cloud_key = f"@cloud:{flow.name}"
        if flow.source:
            routes.append(Route(flow.source, valve_key, "physical"))
        else:
            routes.append(Route(cloud_key, valve_key, "physical"))
        if flow.target:
            routes.append(Route(valve_key, flow.target, "physical"))
        else:
            routes.append(Route(valve_key, cloud_key, "physical"))

    pair_slots: dict[tuple[str, str], int] = {}
    for link in spec.links:
        if link.source not in shapes or link.target not in shapes:
            continue
        pair = tuple(sorted((link.source, link.target)))
        slot = pair_slots.get(pair, 0)
        pair_slots[pair] = slot + 1
        control = _choose_control(shapes[link.source], shapes[link.target], shapes.values(), slot)
        routes.append(Route(link.source, link.target, "information", control, link.polarity))

    return Scene(width=width, height=height, title=spec.title, shapes=shapes, routes=routes)
