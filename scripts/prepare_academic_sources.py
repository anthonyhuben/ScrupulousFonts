#!/usr/bin/env python3
"""Recreate Academic's editable weight masters from the four reference sources."""

import argparse
import re
from collections import Counter, defaultdict
from functools import lru_cache
from io import StringIO
from math import hypot, inf
from pathlib import Path

from booleanOperations import union
from fontTools.feaLib import ast
from fontTools.feaLib.parser import Parser
from fontTools.misc.bezierTools import calcCubicParameters, solveCubic, splitCubicAtTC
from fontTools.misc.transform import Transform
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.basePen import BasePen
from fontTools.pens.pointPen import PointToSegmentPen
from fontTools.pens.transformPen import TransformPen
from glyphsLib import GSFont
from glyphsLib.builder.transformations.propagate_anchors import propagate_all_anchors
from glyphsLib.classes import GSAnchor, GSAxis, GSNode, GSPath
from glyphsLib.types import Point as GSPoint
from ufoLib2.objects import Contour, Point

from build_families import ACADEMIC_FAMILY as FAMILY
from build_sources import ACADEMIC_ACCENT_LOOKUPS, ACADEMIC_MARK_LOOKUPS


ROOT = Path(__file__).resolve().parents[1] / "sources"
REFERENCE_STYLES = (("", " Bold"), (" Italic", " BoldItalic"))

# These glyphs change from overlapping parts to a fused outline, or vice versa.
# Union is restricted to these designs, including glyphs with a changing counter.
JOINED_OUTLINES = {
    "uni1E28", "uni1E29", "uni01EA", "uni01EB", "uni01EC", "uni01ED",
    "uni0228", "uni0229", "uni1E1C", "uni1E1D", "uni2C62", "uniAB48", "uniAB54",
    "Aring", "Aringacute", "uni212B",
}
CHANGING_COUNTERS = {
    "uni20A5", "uni20A6", "uni20A9", "uni211F", "uniAB5D",
    "uni0246", "uni0247", "uni02E0",
}
# At these joins, the reference has a narrow gap at one end and a continuous
# outline at the other. Each endpoint is (contour, start node, line fraction).
# A pair of coincident lines across the gap adds no ink to the reference.
BRIDGES = {
    (False, "peseta", 0): [((1, 14, 0), (2, 14, 0)), ((1, 8, 0), (2, 25, 0))],
    (True, "peseta", 0): [((1, 2, 0), (2, 27, 0)), ((1, 43, 0), (2, 2, 0))],
    (False, "uniA65D", 0): [((0, 3, .45), (1, 3, .5))],
    (True, "uni02A6", 0): [((0, 12, .43), (1, 2, .68))],
    (False, "uni023E", 1): [((0, 0, .13), (1, 0, .7))],
    (True, "uni023E", 1): [((0, 0, .13), (1, 1, .7))],
}
OVERLAPPING_OUTLINES = {"uni2104": 1, "uniAB39": 0, "uniAB3F": 1}
POINT_MATCHING = {
    (False, "uni1E28"): (0.027, 0.020),
    (False, "germandbls"): (0.040, 0.008),
}
# Two light italic composites reference the opposite Greek breathing. Keep
# the acute accent's position when substituting the correctly named component.
ITALIC_BREATHINGS = {
    "uni03C5030403130301": ("uni1FDE", "uni1FCE", 40),
    "uni1FAD": ("uni1FCE", "uni1FDE", -40),
}


class OutlinePen(BasePen):
    """Collect individual line and cubic segments using complex coordinates."""

    def __init__(self):
        super().__init__(None)
        self.contours = []

    def _moveTo(self, point):
        self.start = self.current = complex(*point)
        self.contours.append([])

    def _lineTo(self, point):
        end = complex(*point)
        self.contours[-1].append((self.current, end))
        self.current = end

    def _curveToOne(self, control1, control2, point):
        end = complex(*point)
        self.contours[-1].append((self.current, complex(*control1), complex(*control2), end))
        self.current = end

    def _closePath(self):
        if self.current != self.start:
            self._lineTo((self.start.real, self.start.imag))

    def _endPath(self):
        raise ValueError("Academic's contours must be closed")


def outlines(layer, transform=Transform(), *, decompose=False):
    pen = OutlinePen()
    for shape in layer.shapes:
        if isinstance(shape, GSPath):
            shape.draw(TransformPen(pen, transform))
        elif decompose:
            base = layer.parent.parent.glyphs[shape.name].layers[layer.associatedMasterId]
            pen.contours.extend(
                outlines(base, transform.transform(shape.transform), decompose=True)
            )
    return pen.contours


def draw_contour(contour, pen):
    def xy(point):
        return point.real, point.imag

    pen.moveTo(xy(contour[0][0]))
    for segment in contour:
        if len(segment) == 2:
            pen.lineTo(xy(segment[-1]))
        else:
            pen.curveTo(*(xy(point) for point in segment[1:]))
    pen.closePath()


def united(contours):
    pen = OutlinePen()
    ufo_contours = [
        Contour([Point(*node.position, None if node.type == "offcurve" else node.type)
                 for node in as_path(contour).nodes])
        for contour in contours
    ]
    union(ufo_contours, PointToSegmentPen(pen))
    return pen.contours


def as_path(contour):
    path = GSPath()
    nodes = []
    for segment, following in zip(contour, contour[1:] + contour[:1]):
        tangent_in = unit(segment[-1] - segment[-2])
        tangent_out = unit(following[1] - following[0])
        smooth = (
            (len(segment) == 4 or len(following) == 4)
            and abs(tangent_in - tangent_out) < 0.001
            and tangent_in != 0
        )
        for index, point in enumerate(segment[1:], 1):
            kind = "line" if len(segment) == 2 else "curve" if index == 3 else "offcurve"
            nodes.append(GSNode((point.real, point.imag), type=kind, smooth=smooth and kind != "offcurve"))
    path.nodes = nodes
    return path


def contour_geometry(contour):
    pen = AreaPen(None)
    draw_contour(contour, pen)
    points = [point for segment in contour for point in segment]
    left, right = min(p.real for p in points), max(p.real for p in points)
    bottom, top = min(p.imag for p in points), max(p.imag for p in points)
    return complex((left + right) / 2, (bottom + top) / 2), right - left, top - bottom, pen.value


def contour_pairs(light, bold):
    """Minimize global contour assignment cost, leaving surplus contours unpaired."""
    left = [contour_geometry(c) for c in light]
    right = [contour_geometry(c) for c in bold]

    def cost(a, b):
        p, w, h, area = a
        q, x, y, other_area = b
        direction = 1e8 if area * other_area < 0 else 0
        return abs(p - q)**2 + ((w - x)**2 + (h - y)**2) / 3 + direction

    @lru_cache(None)
    def assign(index, used):
        if index == len(left):
            return 0, ()
        candidates = []
        if len(left) - index > len(right) - used.bit_count():
            score, pairs = assign(index + 1, used)
            candidates.append((score, ((index, None),) + pairs))
        for j, geometry in enumerate(right):
            if not used & (1 << j):
                score, pairs = assign(index + 1, used | (1 << j))
                candidates.append((score + cost(left[index], geometry), ((index, j),) + pairs))
        return min(candidates, key=lambda item: item[0])

    _, pairs = assign(0, 0)
    used = {j for _, j in pairs}
    return (*pairs, *((None, j) for j in range(len(bold)) if j not in used))


def unit(vector):
    return vector / abs(vector) if vector else 0j


def vertices(contour):
    center, width, height, _ = contour_geometry(contour)
    for previous, segment in zip(contour[-1:] + contour[:-1], contour):
        point = segment[0]
        relative = point - center
        outgoing = unit(next((p - point for p in segment[1:] if p != point), 0))
        incoming = unit(next((point - p for p in previous[-2::-1] if p != point), 0))
        yield complex(relative.real / max(width, 75), relative.imag / max(height, 75)), incoming, outgoing


def match_vertices(light, bold, tangent_cost, gap_cost):
    """Align the closed contours by position and their incoming and outgoing tangents."""
    a, b = list(vertices(light)), list(vertices(bold))
    m, n = len(a), len(b)
    costs = [
        [abs(p - q)**2 + tangent_cost * (abs(i - j)**2 + abs(o - u)**2)
         for q, j, u in b]
        for p, i, o in a
    ]
    skip_a = [gap_cost + 0.012 * abs(i - o) for _, i, o in a]
    skip_b = [gap_cost + 0.012 * abs(i - o) for _, i, o in b]

    # Use several well-matching vertices as candidate starts. Each alignment can
    # skip extra points in both masters before the next corresponding vertex.
    starts = sorted((costs[i][j], i, j) for i in range(m) for j in range(n))[:8]
    best_score = inf
    best = None
    for start_cost, start_a, start_b in starts:
        ar = [(start_a + i) % m for i in range(m)]
        br = [(start_b + j) % n for j in range(n)]
        rows = [[(inf, 0)] * (n + 1) for _ in range(m + 1)]
        rows[1][1] = start_cost, 0
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if i == j == 1:
                    continue
                tail = []
                if i > 1:
                    tail.append((rows[i - 1][j][0] + skip_a[ar[i - 1]], 1))
                if j > 1:
                    tail.append((rows[i][j - 1][0] + skip_b[br[j - 1]], 2))
                if i > 1 and j > 1:
                    tail.append((rows[i - 1][j - 1][0] + costs[ar[i - 1]][br[j - 1]], 0))
                rows[i][j] = min(tail)
        if rows[m][n][0] < best_score:
            best_score = rows[m][n][0]
            i, j = m, n
            matches = []
            while i and j:
                _, operation = rows[i][j]
                if operation == 0:
                    matches.append((ar[i - 1], br[j - 1]))
                i -= operation != 2
                j -= operation != 1
            best = matches[::-1]
    return best


def cubic(segment):
    if len(segment) == 4:
        return segment
    start, end = segment
    return start, start + (end - start) / 3, start + (end - start) * 2 / 3, end


def arc_lengths(segment):
    if len(segment) == 2:
        return [0, abs(segment[1] - segment[0])]
    a, b, c, d = segment
    lengths = [0]
    last = a
    for i in range(1, 13):
        t = i / 12
        s = 1 - t
        point = s**3 * a + 3 * s*s*t * b + 3 * s*t*t * c + t**3 * d
        lengths.append(lengths[-1] + abs(point - last))
        last = point
    return lengths


def span(contour, start, end):
    if start >= end:
        return contour[start:] + contour[:end]
    return contour[start:end]


def add_knots(first, second):
    """Subdivide each span at the other span's internal arc-length fractions."""
    def proportions(segments):
        samples = [arc_lengths(s) for s in segments]
        knots = [0.]
        for sample in samples:
            knots.append(knots[-1] + max(sample[-1], 1e-7))
        return [knot / knots[-1] for knot in knots], samples

    def subdivide(segments, knots, samples, new_knots):
        result = []
        for index, segment in enumerate(segments):
            start, end = knots[index:index + 2]
            cuts = []
            sample = samples[index]
            for knot in new_knots:
                if start < knot < end:
                    fraction = (knot - start) / (end - start)
                    target = fraction * sample[-1]
                    for i, (a, b) in enumerate(zip(sample, sample[1:])):
                        if a <= target <= b and b > a:
                            fraction = (i + (target - a) / (b - a)) / (len(sample) - 1)
                            break
                    cuts.append(fraction)
            if len(segment) == 2:
                a, b = segment
                points = [a] + [a + t * (b - a) for t in cuts] + [b]
                result.extend(zip(points, points[1:]))
            else:
                result.extend(splitCubicAtTC(*segment, *cuts) if cuts else [segment])
        return result

    a, a_samples = proportions(first)
    b, b_samples = proportions(second)
    # Each unmatched point gets a corresponding split even if the nominal
    # fractions coincide. Keep the knots distinct without changing either path.
    b_for_a = [k + 1e-8 if k in a else k for k in b[1:-1]]
    a_for_b = [k - 1e-8 if k in b else k for k in a[1:-1]]
    return subdivide(first, a, a_samples, b_for_a), subdivide(second, b, b_samples, a_for_b)


def compatible_contours(light, bold, matching):
    matches = match_vertices(light, bold, *matching)
    a, b = [], []
    for (i, j), (k, l) in zip(matches, matches[1:] + matches[:1]):
        x, y = add_knots(span(light, i, k), span(bold, j, l))
        for first, second in zip(x, y, strict=True):
            if len(first) != len(second):
                first, second = cubic(first), cubic(second)
            a.append(first)
            b.append(second)
    return a, b


def shape_signature(layer):
    return [(type(shape), getattr(shape, "name", None)) for shape in layer.shapes]


def bridge(contours, first, second):
    def rotate(contour, index, fraction):
        if not fraction:
            return contour[index:] + contour[:index]
        start, end = contour[index]
        point = start + fraction * (end - start)
        return [(point, end)] + contour[index + 1:] + contour[:index] + [(start, point)]

    i, j = first[0], second[0]
    a, b = rotate(contours[i], *first[1:]), rotate(contours[j], *second[1:])
    p, q = a[0][0], b[0][0]
    joined = [(p, q)] + b + [(q, p)] + a
    return [joined if index == i else contour for index, contour in enumerate(contours) if index != j]


def reconcile_shapes(name, italic, light, bold, references):
    reordered = reorder_components(light, bold)
    decompose = shape_signature(light) != shape_signature(bold)
    geometry = (
        [outlines(layer, decompose=True) for layer in references]
        if decompose else [outlines(layer) for layer in (light, bold)]
    )
    if name == "uniAB54" and not italic:
        # The two Bold ring contours are both clockwise in the reference.
        # Correct the exterior winding so its drawn counter remains open.
        geometry[1][1] = [segment[::-1] for segment in reversed(geometry[1][1])]
    if name == "uni02CF" and not italic:
        # Regular duplicated the low grave at U+02CF. Mirror the original about
        # its center to restore a rising acute with the same bounds and advance.
        contour = geometry[0][0]
        center, _, _, _ = contour_geometry(contour)
        geometry[0][0] = [
            tuple(complex(2 * center.real - p.real, p.imag) for p in reversed(segment))
            for segment in reversed(contour)
        ]
    if name in OVERLAPPING_OUTLINES and (
        sum(contour_geometry(c)[3] < 0 for c in geometry[0])
        != sum(contour_geometry(c)[3] < 0 for c in geometry[1])
    ):
        master = OVERLAPPING_OUTLINES[name]
        geometry[master] = united(geometry[master])
    if len(geometry[0]) != len(geometry[1]):
        if name in JOINED_OUTLINES:
            larger = int(len(geometry[0]) < len(geometry[1]))
            geometry[larger] = united(geometry[larger])
        for master in (0, 1):
            for outer, inner in BRIDGES.get((italic, name, master), ()):
                geometry[master] = bridge(geometry[master], outer, inner)
    first, second = geometry
    result = [[], []]
    if all(first) and all(second) and max(len(first), len(second)) >= 15:
        # Academic's complex modular outlines already have matching contours.
        pairs = list(zip(range(len(first)), range(len(second)), strict=True))
    else:
        pairs = contour_pairs(first, second)
    for i, j in pairs:
        if i is None or j is None:
            if name not in CHANGING_COUNTERS:
                raise ValueError(f"{name} ({italic=}) has unmatched contours {i}, {j}")
            original = first[i] if j is None else second[j]
            center, _, _, area = contour_geometry(original)
            if area >= 0:
                raise ValueError(f"{name} has an unmatched exterior contour")
            collapsed = [tuple(center for _ in segment) for segment in original]
            a, b = (collapsed, original) if i is None else (original, collapsed)
        else:
            a, b = first[i], second[j]
            if contour_geometry(a)[3] * contour_geometry(b)[3] < 0:
                raise ValueError(f"{name} ({italic=}) has differently wound contours {i}, {j}")
            a, b = compatible_contours(a, b, POINT_MATCHING.get((italic, name), (0.027, 0.014)))
        result[0].append(as_path(a))
        result[1].append(as_path(b))
    for layer, paths in zip((light, bold), result):
        if decompose:
            layer.shapes = paths
        else:
            replacements = iter(paths)
            layer.shapes = [
                next(replacements) if isinstance(shape, GSPath) else shape for shape in layer.shapes
            ]
    return decompose or reordered


def reconcile_anchors(light, bold, references, changed_components):
    # Retain inherited positions when changing the component list or when a
    # reference supplies an inherited anchor at only one endpoint.
    names = [{anchor.name for anchor in layer.anchors} for layer in references]
    if changed_components or names[0] != names[1]:
        for layer, reference in zip((light, bold), references):
            layer.anchors = [GSAnchor(anchor.name, GSPoint(*anchor.position)) for anchor in reference.anchors]
    anchors = [{anchor.name: anchor for anchor in layer.anchors} for layer in (light, bold)]
    # Prefer the anchor already present on the corresponding base component.
    # For anchors missing from an outline, translate the other master's anchor
    # by half the advance change, retaining its original vertical placement.
    for index, (layer, other) in enumerate(((light, bold), (bold, light))):
        for name in anchors[1 - index].keys() - anchors[index].keys():
            source = anchors[1 - index][name].position
            point = (source.x + (layer.width - other.width) / 2, source.y)
            reference = references[index]
            for component in reference.components:
                base = reference.parent.parent.glyphs[component.name].layers[reference.associatedMasterId]
                anchor = base.anchors[name]
                if anchor is not None:
                    point = Transform(*component.transform).transformPoint(tuple(anchor.position))
                    break
            anchors[index][name] = GSAnchor(name, GSPoint(*point))
        layer.anchors = [anchors[index][name] for name in sorted(anchors[index])]


def reorder_components(light, bold):
    """Keep interchangeable components paired by their placements."""
    if light.paths or bold.paths:
        return False
    first, second = list(light.components), list(bold.components)
    if Counter(c.name for c in first) != Counter(c.name for c in second):
        return False
    candidates = defaultdict(list)
    for component in second:
        candidates[component.name].append(component)
    ordered = []
    for component in first:
        options = candidates[component.name]
        x, y = component.position
        match = min(options, key=lambda c: (x - c.position.x)**2 + (y - c.position.y)**2)
        options.remove(match)
        ordered.append(match)
    if ordered == second:
        return False
    bold.shapes = ordered
    return True


def positioning(font):
    """Read the four Hebrew lookups as per-glyph coordinates."""
    prefixes = {prefix.name: prefix.code for prefix in font.featurePrefixes}
    syntax = Parser(StringIO("\n".join(prefixes[name] for name in ACADEMIC_MARK_LOOKUPS))).parse()
    result = {}
    for statement in syntax.statements:
        if isinstance(statement, ast.MarkClassDefinition):
            label = ("markClass", statement.markClass.name)
            anchors = [(statement.anchor, statement.glyphSet())]
        elif isinstance(statement, ast.LookupBlock):
            label = ("pos base", statement.name)
            anchors = [
                (anchor, rule.base.glyphSet())
                for rule in statement.statements if isinstance(rule, ast.MarkBasePosStatement)
                for anchor, _ in rule.marks
            ]
        else:
            continue
        entries = result.setdefault(label, {})
        for anchor, glyphs in anchors:
            for glyph in glyphs:
                if glyph in entries:
                    raise ValueError(f"Duplicate positioning for {glyph} in {label}")
                entries[glyph] = anchor.x, anchor.y
    return result


def scalar(light, bold):
    return str(light) if light == bold else f"(wght=400:{light} wght=700:{bold})"


def interpolate_value_records(light, bold, lookups):
    # These lookups have the same glyph coverage and rule order in both masters.
    # Pair the four-number positioning records while checking the rest verbatim.
    records = re.compile(r"<(-?\d+) (-?\d+) (-?\d+) (-?\d+)>")
    first, second = [{prefix.name: prefix.code for prefix in f.featurePrefixes} for f in (light, bold)]
    for name in lookups:
        a, b = first[name], second[name]
        if records.sub("<values>", a) != records.sub("<values>", b):
            raise ValueError(f"Hebrew positioning rules differ in {name}")
        alternate = iter(records.findall(b))
        yield records.sub(
            lambda m: "<" + " ".join(scalar(x, y) for x, y in zip(m.groups(), next(alternate))) + ">",
            a,
        )


def write_positioning(light, bold, destination):
    first, second = positioning(light), positioning(bold)
    if first.keys() != second.keys():
        raise ValueError("Hebrew positioning lookup sets differ")
    classes = [name for kind, name in first if kind == "markClass"]

    def rules(kind, label, mark_class):
        a, b = first[kind, label], second[kind, label]
        if a.keys() != b.keys():
            raise ValueError(f"Hebrew glyph coverage differs in {label}")
        groups = defaultdict(list)
        for name in a:
            groups[tuple(scalar(x, y) for x, y in zip(a[name], b[name]))].append(name)
        for (x, y), glyphs in groups.items():
            target = glyphs[0] if len(glyphs) == 1 else "[{}]".format(" ".join(glyphs))
            suffix = f"@{mark_class}" if kind == "markClass" else f"mark @{mark_class}"
            yield f"{kind} {target} <anchor {x} {y}> {suffix};"

    lines = ["# Academic Hebrew mark attachment at wght 400 and 700.", ""]
    for lookup, mark_class in zip(ACADEMIC_MARK_LOOKUPS, classes, strict=True):
        lines.extend(rules("markClass", mark_class, mark_class))
        lines.extend(["", f"lookup {lookup} {{", "    lookupflag RightToLeft;"])
        lines.extend(f"    {rule}" for rule in rules("pos base", lookup, mark_class))
        lines.extend([f"}} {lookup};", ""])
    lines.extend(interpolate_value_records(light, bold, ACADEMIC_ACCENT_LOOKUPS))
    destination.write_text("\n".join(lines), encoding="utf-8")


def master_pair(reference_dir, italic):
    paths = [reference_dir / f"{FAMILY}{style}.glyphs" for style in REFERENCE_STYLES[italic]]
    light, bold = map(GSFont, paths)
    target = ROOT / f"{FAMILY}{' Italic' if italic else ''} Variable.glyphs"
    light_master, bold_master = light.masters[0], bold.masters[0]
    light_id, bold_id = light_master.id, bold_master.id
    if {g.name for g in light.glyphs} != {g.name for g in bold.glyphs}:
        raise ValueError("Academic's master glyph sets differ")
    for glyph in light.glyphs:
        other = bold.glyphs[glyph.name]
        if glyph.unicodes != other.unicodes or glyph.export != other.export:
            raise ValueError(f"{glyph.name} has differing encoding or export flags")
        if glyph.subCategory == "Nonspacing" and other.subCategory == "Spacing Combining":
            # The master advances are already correct. Use the spacing category
            # so Glyphs export does not zero the Bold master advance.
            glyph.subCategory = other.subCategory
    # Snapshot component outlines and inherited anchors before editing them.
    original_light, original_bold = map(GSFont, paths)
    if italic:
        for font in (light, original_light):
            for glyph, (old, new, dx) in ITALIC_BREATHINGS.items():
                layer = font.glyphs[glyph].layers[0]
                accent = next(component for component in layer.components if component.name == old)
                accent.name = new
                x, y = accent.position
                accent.position = (x + dx, y)
    for reference in (original_light, original_bold):
        propagate_all_anchors(reference)
    for glyph in light.glyphs:
        other = bold.glyphs[glyph.name]
        first, second = glyph.layers[light_id], other.layers[bold_id]
        references = [font.glyphs[glyph.name].layers[0] for font in (original_light, original_bold)]
        changed_components = reconcile_shapes(glyph.name, italic, first, second, references)
        reconcile_anchors(first, second, references, changed_components)

    write_positioning(light, bold, target.with_suffix(".fea"))
    prefixes = [prefix for prefix in light.featurePrefixes if prefix.code.strip()]
    # Keep the 400 lookups in Glyphs for editor preview. The build replaces
    # these code blocks with the interpolating version.
    light.featurePrefixes = prefixes
    light.format_version = 3
    light.axes = [GSAxis("Weight", "wght")]
    light.masters.append(bold_master)
    light.instances.append(bold.instances[0])
    light.customParameters["Variable Font Origin"] = light_id
    # Keep the original exception pairs, including bold-only pairs.
    for side in ("kerningLTR", "kerningRTL", "kerningVertical"):
        if bold_id in getattr(bold, side):
            getattr(light, side)[bold_id] = getattr(bold, side)[bold_id]
    for weight, master, instance in zip((400, 700), light.masters, light.instances, strict=True):
        master.axes = [weight]
        master.customParameters["weightClass"] = weight
        instance.axes = [weight]
        instance.linkStyle = "Regular" if instance.isBold or instance.isItalic else ""
        instance.customParameters["postscriptFontName"] = f"{FAMILY}-{instance.name.replace(' ', '')}"
    for glyph in light.glyphs:
        glyph.layers.append(bold.glyphs[glyph.name].layers[bold_id])
    slash_zeros(light)
    light.save(target)


def zero_counter_section(contour, center, slope, distance, *, upper):
    """Keep the part of the cubic counter on one side of a slash edge."""
    def height(point):
        offset = point - center
        return offset.imag - slope * offset.real - distance

    segments = []
    for segment in contour:
        coefficients = calcCubicParameters(*[(0, height(point)) for point in segment])
        roots = solveCubic(*(y for _, y in coefficients))
        cuts = sorted(t for t in roots if 0 < t < 1)
        segments.extend(splitCubicAtTC(*segment, *cuts) if cuts else [segment])

    keep = [(height((a + 3 * b + 3 * c + d) / 8) > 0) == upper for a, b, c, d in segments]
    start, = (i for i, kept in enumerate(keep) if kept and not keep[i - 1])
    arc = (segments[start:] + segments[:start])[:sum(keep)]
    return [(arc[-1][-1], arc[0][0]), *arc]


def slash_zeros(font):
    """Draw a weight-matched rising slash within Academic's zero counters."""
    slope = 0.87 if font.masters[0].italicAngle else 1.12
    for name, widths in (("zero", (90, 124)), ("zero.alt", (58, 78)), ("uni2070", (58, 78))):
        layers = [font.glyphs[name].layers[master.id] for master in font.masters]
        halves = []
        for layer, width in zip(layers, widths, strict=True):
            _, counter = outlines(layer)
            center, _, _, _ = contour_geometry(counter)
            radius = width * hypot(1, slope) / 2
            halves.append([
                zero_counter_section(counter, center, slope, radius, upper=True),
                zero_counter_section(counter, center, slope, -radius, upper=False),
            ])

        paths = [[layer.paths[0]] for layer in layers]
        for light, bold in zip(*halves, strict=True):
            for result, contour in zip(paths, compatible_contours(light, bold, (0.027, 0.014)), strict=True):
                result.append(as_path(contour))
        for layer, shapes in zip(layers, paths, strict=True):
            layer.shapes = shapes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference_dir", type=Path, help="directory containing the four original Glyphs files")
    args = parser.parse_args()
    for pair in REFERENCE_STYLES:
        for style in pair:
            path = args.reference_dir / f"{FAMILY}{style}.glyphs"
            if not path.is_file():
                parser.error(f"reference source is missing: {path}")
    master_pair(args.reference_dir, italic=False)
    master_pair(args.reference_dir, italic=True)


if __name__ == "__main__":
    main()
