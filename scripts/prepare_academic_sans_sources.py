#!/usr/bin/env python3
"""Adapt Arimo and Novel Sans outlines to the Academic family."""

import argparse
import re
from math import radians, tan
from pathlib import Path

from fontTools import unicodedata
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.pointPen import PointToSegmentPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from glyphsLib import GSFont

from balance_academic_sans_weights import balance_weights
from build_families import ACADEMIC_FAMILY, ACADEMIC_SANS_FAMILY
from prepare_academic_sources import (
    OutlinePen, as_path, compatible_contours, draw_contour, outlines,
)


SOURCES = Path(__file__).resolve().parents[1] / "sources"
ARIMO_NOTICE = "Copyright 2026 The Arimo Project Authors (https://github.com/googlefonts/arimo)"
NOVEL_NOTICES = (
    "Newsreader (c) 2020 The Newsreader Project Authors",
    "Readerly and Libron (c) 2026 Nico Verbruggen",
    "Copyright 2018 The Crimson Pro Project Authors",
)
SCREENPLAY_NOTICE = "Copyright (c) 2015, Quote-Unquote Apps, for Courier Prime Sans."
HEBREW_ALTERNATES = {
    "alefdagesh", "aleflamedhatafsegol", "aleflamedsegol", "aleflamedtsere",
    "alternativelamed", "finalkafqamats", "finalkafsheva", "lamedholam", "lamedholamdagesh",
}
ACADEMIC_ZEROS = {"zero.alt", "uni2070", "uni2080"}
ARIMO_ALIASES = {"pi1": "pi", "Ohm": "Omega", "UNI2206": "Delta"}
NOVEL_FORMS = {"l", "lslash", "g", "zero", "fi", "fl"}
CAPITAL_I_BASES = {"I", "Ι", "І", "Ӏ"}
I_AND_J_FORMS = ("i", "dotlessi", "dotlessi.alt1", "j", "j.dotless", "jcircumflex")
ITALIC_A_SHIFT = {400: -28, 700: -48}
# Extra clearance after the descending italic f, at Regular and Bold.
ITALIC_F_CLEARANCE = {
    "b": (45, 30), "f": (0, 25), "h": (45, 40), "i": (0, 25), "j": (0, 25),
    "k": (45, 40), "l": (90, 145), "s": (30, 15), "t": (50, 95),
    "v": (40, 40), "w": (65, 65), "y": (35, 30),
}
# Extra width, depth below, and height above each Novel Sans counter.
G_COUNTER_EXPANSION = {
    400: ((24, 22, 33), (34, 23, 22)),
    700: ((52, 26, 47), (50, 37, 35)),
}
X_HEIGHT = 1016
MIN_TEXT_WIDTH_SCALE = 0.91
TOP_ANCHORS = {"Anchor29", "Anchor30", "Anchor33"}
BOTTOM_ANCHORS = {"Anchor31", "Anchor45", "Anchor47"}
ADVANCE_ANCHORS = {"Anchor39", "Anchor40", "Anchor42"}
ITALIC_CONTOUR_MATCHES = {"uni1DA6": (0,), "uni20AF": (3,), "uni20B7": (3,), "uniA7F8": (0, 1)}


def resize_height(y, source, target):
    """Map baseline, x-height, cap height and ascender to their new positions."""
    for index, limit in enumerate(source[1:]):
        if y <= limit:
            start = source[index]
            return target[index] + (y - start) * (target[index + 1] - target[index]) / (limit - start)
    return y + target[-1] - source[-1]


def donor_name(glyph, cmap):
    # Preserve Academic's pointed Hebrew, combining marks, and slashed small zeros.
    name = glyph.name
    if glyph.category == "Mark" or name in ACADEMIC_ZEROS or name in HEBREW_ALTERNATES:
        return None
    if glyph.unicode:
        code = int(glyph.unicode, 16)
        char = chr(code)
        if unicodedata.script(char) == "Hebr":
            return None
        # Leave Academic's spaces, rules, arrows, and reference marks in place.
        category = unicodedata.category(char)
        if category[0] in "LN" or category == "Sc" or char in "!?&@#%‰‱©®™":
            return cmap.get(code)
        if name in {"uniFB01", "uniFB02"}:
            return cmap.get(code)
        return None
    if name.startswith("uni05") or name.endswith(".cap"):
        return None
    if (
        name in ARIMO_ALIASES
        or re.fullmatch(r"uni0(?:3[B-C][0-9A-F](?:03[0-9A-F]{2})+|4[0-9A-F]{2}\.loclSRB)", name)
        or name in {"bari.dotless", "dottediacute", "dotlessi.alt1", "Eng.alt1", "Eng.alt2", "Eng.alt3"}
        or name.endswith(".loclMAH")
        or re.fullmatch(r"(?:one|two|three|four|five|six|seven|eight|nine)\.alt", name)
    ):
        return ARIMO_ALIASES.get(name, name)
    return None


def unslanted_bounds(contour, slant):
    points = [point for segment in contour for point in segment]
    xs = [point.real - slant * point.imag for point in points]
    ys = [point.imag for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def resize_contour(contour, slant, *, x_scale=1, y_scale=1, center_x=None):
    left, bottom, right, top = unslanted_bounds(contour, slant)
    if center_x is None:
        center_x = (left + right) / 2
    center_y = (bottom + top) / 2

    def resize(point):
        x = center_x + (point.real - slant * point.imag - center_x) * x_scale
        y = center_y + (point.imag - center_y) * y_scale
        return complex(x + slant * y, y)

    return [tuple(resize(point) for point in segment) for segment in contour]


def open_g_counters(contours, weight, slant):
    """Lighten both bowls by opening the counters in unslanted coordinates."""
    outer, *counters = contours
    opened = []
    for contour, (extra_width, below, above) in zip(
        counters, G_COUNTER_EXPANSION[weight], strict=True,
    ):
        left, bottom, right, top = unslanted_bounds(contour, slant)
        center = (left + right) / 2
        x_scale = 1 + extra_width / (right - left)
        y_scale = 1 + (below + above) / (top - bottom)

        def expand(point):
            x = center + (point.real - slant * point.imag - center) * x_scale
            y = bottom - below + (point.imag - bottom) * y_scale
            return complex(x + slant * y, y)

        opened.append([tuple(expand(point) for point in segment) for segment in contour])
    return [outer, *opened]


def novel_forms(font, master, donor, donor_heights, donor_slant):
    """Register the Novel Sans forms to the surrounding Arimo outlines."""
    names = NOVEL_FORMS.copy()
    if master.italicAngle:
        names.update(("a", "f"))
    source_heights = (-496, 0, master.xHeight, master.capHeight, 1558)
    novel_slant = tan(radians(master.italicAngle))
    forms = {}
    for name in sorted(names):
        layer = font.glyphs[name].layers[master.id]
        original = donor[name]
        contours = outlines(layer, decompose=True)
        width_scale = min(2048 / font.upm, original.width / (layer.width * 0.94))
        if name == "g":
            width_scale *= 0.94
            contours = open_g_counters(contours, master.axes[0], novel_slant)
        elif name == "f":
            width_scale = max(width_scale, 0.81)
        if name in {"f", "fi", "fl"}:
            # The rounded crossbar on these forms is a separate contour.
            crossbar_scale = 0.80 if master.italicAngle else 0.86
            contours[1] = resize_contour(contours[1], novel_slant, y_scale=crossbar_scale)
        bearing_shift = (original.width - layer.width * width_scale) / 2
        # Keep the ascender stem near the placement of Arimo's straight stem.
        if name in {"l", "lslash"}:
            bearing_shift -= 30

        def map_point(point):
            y = resize_height(point.imag, source_heights, donor_heights)
            x = (point.real - novel_slant * point.imag) * width_scale + donor_slant * y
            return complex(x + bearing_shift, y)

        forms[name] = [
            [tuple(map_point(point) for point in segment) for segment in contour]
            for contour in contours
        ]
    return forms


class DonorPen(OutlinePen):
    def __init__(self, glyphs, replacements):
        super().__init__()
        self.glyphSet = glyphs
        self.replacements = replacements

    def draw_glyph(self, name):
        self.draw_into(name, self)

    def draw_into(self, name, pen):
        if name in self.replacements:
            for contour in self.replacements[name]:
                draw_contour(contour, pen)
        else:
            # Preserve a closing straight segment even if its endpoints
            # coincide at only one weight.
            self.glyphSet[name].drawPoints(PointToSegmentPen(pen, outputImpliedClosingLine=True))

    def addComponent(self, name, transformation):
        self.draw_into(name, TransformPen(self, transformation))


def tune_arimo_stems(donor, weight, slant):
    """Bring the straight stems of i, j and upright f closer to n and h."""
    forms = {}
    stem_scale = 0.90 if weight == 400 else 0.92
    for name in I_AND_J_FORMS:
        pen = DonorPen(donor, {})
        pen.draw_glyph(name)
        # Scale about the stem, so j keeps its dot centered over its stem.
        stem_xs = [
            point.real - slant * point.imag
            for contour in pen.contours for segment in contour for point in segment
            if 1000 <= point.imag <= 1090
        ]
        center_x = (min(stem_xs) + max(stem_xs)) / 2
        scale = stem_scale
        if name == "dotlessi" and weight == 400:
            scale = 0.94  # The wider source advance already limits its fitted stem.
        elif name.startswith("j") and not slant and weight == 700:
            scale = 0.89
        forms[name] = [
            resize_contour(
                contour, slant, x_scale=scale, center_x=center_x,
                y_scale=0.94 if name in {"i", "j"} and contour[0][0].imag > 1100 else 1,
            )
            for contour in pen.contours
        ]
    if not slant:
        pen = DonorPen(donor, {})
        pen.draw_glyph("f")
        forms["f"] = [resize_contour(contour, slant, x_scale=stem_scale) for contour in pen.contours]
    return forms


def match_fi_to_i(forms, slant):
    """Place the text i at the existing fi dot position."""
    f_stem, crossbar, _, ligature_dot = forms["fi"]
    dot = max(forms["i"], key=lambda contour: unslanted_bounds(contour, slant)[1])
    left, _, right, _ = unslanted_bounds(dot, slant)
    ligature_left, _, ligature_right, _ = unslanted_bounds(ligature_dot, slant)
    shift = (ligature_left + ligature_right - left - right) / 2
    return [
        f_stem,
        crossbar,
        *([tuple(point + shift for point in segment) for segment in contour] for contour in forms["i"]),
    ]


def move_anchors(layer, old_bounds, new_bounds, advance_delta):
    old_left, old_bottom, old_right, old_top = old_bounds
    left, bottom, right, top = new_bounds
    for anchor in layer.anchors:
        x, y = anchor.position
        if anchor.name in TOP_ANCHORS:
            dy = top - old_top
        elif anchor.name in BOTTOM_ANCHORS:
            dy = bottom - old_bottom
        elif anchor.name in ADVANCE_ANCHORS:
            anchor.position = (x + advance_delta, y)
            continue
        else:
            continue
        # Keep the reference's optical offsets and its clearance over the letter.
        dx = (left + right - old_left - old_right) / 2
        anchor.position = (round(x + dx), round(y + dy))


def text_letter(glyph):
    if glyph.unicode:
        return unicodedata.category(chr(int(glyph.unicode, 16))) in {"Ll", "Lu", "Lt"}
    return (
        ".locl" in glyph.name
        or glyph.name.startswith("uni03")
        or glyph.name in {"pi1", "Ohm", "UNI2206", "bari.dotless", "dottediacute", "dotlessi.alt1"}
        or glyph.name.startswith("Eng.alt")
    )


def redraw_layer(layer, name, donor, replacements, donor_heights, heights, slants):
    pen = DonorPen(donor, replacements)
    pen.draw_glyph(name)
    if not pen.contours:
        return
    width = donor[name].width
    original_advance = layer.width
    glyph = layer.parent
    base = unicodedata.normalize("NFD", chr(int(glyph.unicode, 16)))[0] if glyph.unicode else ""
    # A Times-compatible advance can be very narrow for a sans shape. Limit
    # horizontal compression on text letters and carry the extra width into
    # the advance so that the donor's sidebearings open along with its strokes.
    if base in CAPITAL_I_BASES:
        # Use the spacing for the straight stem, including its accented forms
        # and the extra space for Greek accents placed before the capital.
        layer.width = round(width)
    elif width and layer.width and text_letter(glyph):
        minimum = 1.05 if name == "f" and slants[1] else MIN_TEXT_WIDTH_SCALE
        layer.width = max(original_advance, round(width * minimum))
    x_scale = min(1.06, layer.width / width) if width and layer.width else 1
    bearing_shift = (layer.width - width * x_scale) / 2
    donor_slant, academic_slant = slants
    if academic_slant and base == "a":
        # Balance the open left side and the tight exit of the single-storey a.
        bearing_shift += ITALIC_A_SHIFT[layer.master.axes[0]]

    def map_point(point):
        y = resize_height(point.imag, donor_heights, heights)
        x = (point.real - donor_slant * point.imag) * x_scale + academic_slant * y
        return complex(x + bearing_shift, y)

    new_bounds = BoundsPen(None)
    paths = []
    for contour in pen.contours:
        scaled = [tuple(map_point(point) for point in segment) for segment in contour]
        draw_contour(scaled, new_bounds)
        paths.append(as_path(scaled))
    original = layer.bounds
    left, bottom = original.origin
    width, height = original.size
    layer.shapes = paths
    move_anchors(
        layer, (left, bottom, left + width, bottom + height), new_bounds.bounds,
        layer.width - original_advance,
    )


def align_donor_contours(font, *, italic):
    """Pair the contours whose point correspondence differs in the Arimo masters."""
    if not italic:
        for layer in font.glyphs["uniA718"].layers:
            layer.shapes = sorted(
                layer.paths, key=lambda path: path.bounds.size.width, reverse=True,
            )
        return
    for name, indices in ITALIC_CONTOUR_MATCHES.items():
        layers = list(font.glyphs[name].layers)
        shapes = [list(layer.paths) for layer in layers]
        left, right = map(outlines, layers)
        for index in indices:
            matched = compatible_contours(left[index], right[index], (0.027, 0.014))
            for paths, contour in zip(shapes, matched, strict=True):
                paths[index] = as_path(contour)
        for layer, paths in zip(layers, shapes, strict=True):
            layer.shapes = paths


def space_italic_f(font):
    for glyph in font.glyphs:
        if not glyph.unicode:
            continue
        base = unicodedata.normalize("NFD", chr(int(glyph.unicode, 16)))[0]
        base = {"ı": "i", "ȷ": "j"}.get(base, base)
        if base in ITALIC_F_CLEARANCE:
            for master, extra in zip(font.masters, ITALIC_F_CLEARANCE[base], strict=True):
                if extra:
                    pairs = font.kerningLTR[master.id].setdefault("f", {})
                    pairs[glyph.name] = pairs.get(glyph.name, 0) + extra


def name_family(font):
    font.familyName = ACADEMIC_SANS_FAMILY
    font.versionMinor = 341
    font.copyright = "\n".join((font.copyright, ARIMO_NOTICE, SCREENPLAY_NOTICE, *NOVEL_NOTICES))
    font.manufacturer = "Burning Pencils Productions"
    font.manufacturerURL = None
    font.designerURL = None
    font.customParameters["description"] = (
        "Scrupulous-Academic-Sans adapts Scrupulous-Academic with sans-serif outlines "
        "from Arimo and forms inspired by Scrupulous-Screenplay-Sans and Scrupulous-Novel-Sans."
    )
    del font.customParameters["trademark"]
    for instance in font.instances:
        for parameter in instance.customParameters:
            if isinstance(parameter.value, str):
                parameter.value = parameter.value.replace(ACADEMIC_FAMILY, ACADEMIC_SANS_FAMILY)
        panose = instance.customParameters["panose"] or [2, 11, 5, 3, 2, 2, 2, 2, 2, 4]
        panose[1] = 11
        instance.customParameters["panose"] = panose


def prepare_face(arimo, *, italic):
    style = " Italic" if italic else ""
    source = SOURCES / f"{ACADEMIC_FAMILY}{style} Variable.glyphs"
    target = SOURCES / f"{ACADEMIC_SANS_FAMILY}{style} Variable.glyphs"
    academic = GSFont(source)
    novel = GSFont(SOURCES / f"Scrupulous-Novel-Sans{style} Variable.glyphs")
    with TTFont(arimo) as reference:
        if reference["head"].unitsPerEm != academic.upm:
            raise ValueError("Arimo and Academic must use the same units per em")
        cmap = reference.getBestCmap()
        donor_heights = (-425, 0, reference["OS/2"].sxHeight, reference["OS/2"].sCapHeight, 1484)
        donor_slant = tan(radians(-reference["post"].italicAngle))
        for master, novel_master in zip(academic.masters, novel.masters, strict=True):
            donor = reference.getGlyphSet(location={"wght": master.axes[0]})
            heights = (-436, 0, X_HEIGHT, master.capHeight, 1421)
            slants = (donor_slant, tan(radians(master.italicAngle)))
            forms = tune_arimo_stems(donor, master.axes[0], donor_slant)
            forms.update(novel_forms(novel, novel_master, donor, donor_heights, donor_slant))
            forms["fi"] = match_fi_to_i(forms, donor_slant)
            for glyph in academic.glyphs:
                name = donor_name(glyph, cmap)
                if name is not None and name in donor:
                    layer = glyph.layers[master.id]
                    redraw_layer(layer, name, donor, forms, donor_heights, heights, slants)
            master.xHeight = X_HEIGHT

    align_donor_contours(academic, italic=italic)
    balance_weights(academic)
    if italic:
        space_italic_f(academic)
    name_family(academic)
    academic.save(target)
    target.with_suffix(".fea").write_bytes(source.with_suffix(".fea").read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upright", type=Path, help="OFL Arimo upright variable TrueType font")
    parser.add_argument("italic", type=Path, help="OFL Arimo italic variable TrueType font")
    args = parser.parse_args()
    prepare_face(args.upright, italic=False)
    prepare_face(args.italic, italic=True)


if __name__ == "__main__":
    main()
