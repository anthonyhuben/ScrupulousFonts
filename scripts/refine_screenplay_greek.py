#!/usr/bin/env python3
"""Match the Greek text letters to Screenplay's rounded slab serifs."""

import argparse
from math import radians, tan
from pathlib import Path

from fontTools import unicodedata
from fontTools.misc.transform import Transform
from glyphsLib import GSFont

from balance_academic_sans_weights import adjust_strokes
from expand_screenplay_sources import SOURCES, bounds, box_area, clone_paths, encoded_glyphs, rewrite_points
from prepare_academic_sources import OutlinePen, as_path


WIDTH_EXPANSION = {
    **dict.fromkeys("ειζξςτ", 1.18),
    **dict.fromkeys("βγδθνρ", 1.13),
    **dict.fromkeys("αηκλυχ", 1.08),
    **dict.fromkeys("σφψωΛΦΨ", 1.025),
}
NATIVE_ACCENT_BASES = "ΑΕΗΙΟΡΥΩο"
# The scan runs through the stem where it joins the serif. The balance
# allocates the serif's projection to the left or right of that stem.
SERIF_POSITIONS = {
    "β": ((-383, -300, "bottom", 0.43),),
    "η": ((0, 92, "bottom", 0.56), (924, 831, "top", 0.80)),
    "ι": ((924, 832, "top", 0.80),),
    "κ": ((0, 90, "bottom", 0.55), (924, 834, "top", 0.74)),
    "ν": ((924, 831, "top", 0.60),),
    "ρ": ((-383, -304, "bottom", 0.46),),
}


def rounded_slab(left, bottom, width, height, radius):
    pen = OutlinePen()
    right, top = left + width, bottom + height
    k = radius * 0.55228475
    pen.moveTo((left + radius, top))
    pen.lineTo((right - radius, top))
    pen.curveTo((right - radius + k, top), (right, top - radius + k), (right, top - radius))
    pen.lineTo((right, bottom + radius))
    pen.curveTo((right, bottom + radius - k), (right - radius + k, bottom), (right - radius, bottom))
    pen.lineTo((left + radius, bottom))
    pen.curveTo((left + radius - k, bottom), (left, bottom + radius - k), (left, bottom + radius))
    pen.lineTo((left, top - radius))
    pen.curveTo((left, top - radius + k), (left + radius - k, top), (left + radius, top))
    pen.closePath()
    return as_path(pen.contours[0])


def ink_spans(paths, y):
    """Read an outline's ink intervals along a horizontal line."""
    pen = OutlinePen()
    for path in paths:
        path.draw(pen)
    crossings = []
    for contour in pen.contours:
        for segment in contour:
            points = segment
            if len(segment) == 4:
                a, b, c, d = segment
                points = [
                    (1-t)**3*a + 3*t*(1-t)**2*b + 3*t*t*(1-t)*c + t**3*d
                    for t in (i / 24 for i in range(25))
                ]
            for start, end in zip(points, points[1:]):
                if min(start.imag, end.imag) <= y < max(start.imag, end.imag):
                    fraction = (y - start.imag) / (end.imag - start.imag)
                    crossings.append(start.real + fraction * (end.real - start.real))
    crossings.sort()
    return list(zip(crossings[::2], crossings[1::2], strict=True))


def harmonize_body(paths, character, bold, italic, optical_center):
    left, bottom, right, top = bounds(paths)
    width = right - left
    center = (left + right) / 2
    scale = min(WIDTH_EXPANSION[character], 1122 / width)
    rewrite_points(paths, lambda x, y: (center + (x - center) * scale, y))
    outside = max(paths, key=box_area)
    direction = outside.direction
    # Modest vertical expansion gives the curved letters the same stroke
    # contrast as Screenplay's e and o. Trim back some of the added stem width.
    side = 3 - (scale - 1) * (32 if bold else 24)
    cross = 12 if bold else 9
    for path in paths:
        adjust_strokes(path, direction * side, direction * cross)
    left, low, right, high = bounds(paths)
    y_scale = (top - bottom) / (high - low)
    shift = (optical_center - (left + right) / 2) * 0.38
    rewrite_points(paths, lambda x, y: (x + shift, bottom + (y - low) * y_scale))

    body = list(paths)
    for height, probe, edge, balance in SERIF_POSITIONS.get(character, ()):
        if italic and character == "η" and edge == "bottom":
            continue  # The cursive left leg already ends in a curved foot.
        start, end = ink_spans(body, probe)[0]
        projection = 145 if bold else 153
        thickness = 152 if bold else 103
        y = height - thickness if edge == "top" else height
        slab = rounded_slab(start - projection * balance, y, end - start + projection, thickness, 42)
        if slab.direction != direction:
            slab.reverse()
        paths.append(slab)
    return paths


def draw_base(glyph, character, encoded):
    for layer in glyph.layers:
        master = layer.master
        slant = tan(radians(master.italicAngle))
        unslant = Transform(1, 0, -slant, 1, 0, 0)
        bold = master.weightValue > 150
        optical_center = (layer.width - slant * master.xHeight) / 2
        old_bounds = bounds(list(clone_paths(layer)))
        if character == "Γ":
            # Reflect the existing L across the cap height, and restore the
            # original italic angle after moving its baseline slabs to the top.
            base = encoded["L"].layers[master.id]
            reflected = unslant.inverse().transform(Transform(1, 0, 0, -1, 0, master.capHeight))
            paths = list(clone_paths(base, reflected.transform(unslant)))
        elif character == "Θ":
            base = encoded["O"].layers[master.id]
            paths = list(clone_paths(base, unslant))
            left, _, right, _ = bounds(paths)
            bar_width, bar_height = (484, 191) if bold else (440, 126)
            center = (left + right) / 2
            bar = rounded_slab(center - bar_width / 2, (master.capHeight - bar_height) / 2,
                               bar_width, bar_height, 42)
            if bar.direction != max(paths, key=box_area).direction:
                bar.reverse()
            paths.append(bar)
            rewrite_points(paths, lambda x, y: (x + slant * y, y))
        elif character == "Ξ":
            thickness = 184 if bold else 125
            center = (layer.width - slant * master.capHeight) / 2
            paths = [
                rounded_slab(center - width / 2, y, width, thickness, 42)
                for width, y in ((940, 0), (678, (master.capHeight - thickness) / 2),
                                 (940, master.capHeight - thickness))
            ]
            rewrite_points(paths, lambda x, y: (x + slant * y, y))
        else:
            paths = list(clone_paths(layer, unslant))
            harmonize_body(paths, character, bold, bool(slant), optical_center)
            rewrite_points(paths, lambda x, y: (x + slant * y, y))

        layer.shapes = paths
        left, low, right, high = bounds(paths)
        dx = (left + right - old_bounds[0] - old_bounds[2]) / 2
        for anchor in layer.anchors:
            anchor.position.x += dx
            if anchor.name == "top":
                anchor.position.y += high - old_bounds[3]
            elif anchor.name in ("bottom", "cedilla", "ogonek"):
                anchor.position.y += low - old_bounds[1]


def side_clearance(body, marks):
    _, bottom, _, top = bounds(marks)
    left_edges = []
    for y in range(round(bottom) + 1, round(top), 12):
        left = ink_spans(body, y)
        right = ink_spans(marks, y)
        if left and right:
            left_edges.append((left[0][0], right[-1][-1]))
    return left_edges


def clear_leading_accents(body, marks, base, slant):
    gap = 52
    if base == "Α":
        # Taper the long left side of Screenplay A's top slab so a breathing
        # mark can sit beside it. The feet and crossbar keep their native form.
        left, _, right, _ = bounds(body)
        center = (left + right) / 2 + 22

        def taper(x, y):
            fraction = max(0, min(1, (y - 925) / 136))
            return x + max(0, center - x) * fraction * 0.82, y

        rewrite_points(body, taper)

    edges = side_clearance(body, marks)
    needed = max(0, max((accent + gap - stem for stem, accent in edges), default=0))
    slanted = [path.clone() for path in marks]
    rewrite_points(slanted, lambda x, y: (x + slant * y, y))
    left_room = max(0, bounds(slanted)[0] - 24)
    shift = min(needed, left_room)
    rewrite_points(marks, lambda x, y: (x - shift, y))
    if needed > shift:
        # Keep the accents clear of the previous cell. Make up the remaining
        # space by fitting the capital against its existing right bearing.
        _, _, right, _ = bounds(body)
        scale = min((right - accent - gap + shift) / (right - stem) for stem, accent in edges)
        rewrite_points(body, lambda x, y: (right + (x - right) * scale, y))


def replace_accented_bases(font, donor, encoded, bases):
    """Retain Greek accent groups and align them to the new letter bodies."""
    for char, glyph in encoded.items():
        base, *marks = unicodedata.normalize("NFD", char)
        if unicodedata.script(char) != "Grek" or not marks or base not in bases:
            continue
        for index, (layer, master) in enumerate(zip(glyph.layers, font.masters, strict=True)):
            # The import wrote the donor's body contours first, followed by
            # the accent contours in their original order.
            count = len(list(clone_paths(donor[base].layers[index])))
            slant = tan(radians(master.italicAngle))
            unslant = Transform(1, 0, -slant, 1, 0, 0)
            old_paths = list(clone_paths(layer, unslant))
            body, accents = old_paths[:count], old_paths[count:]
            left, low, right, high = bounds(body)
            center = (left + right) / 2
            new_paths = list(clone_paths(encoded[base].layers[master.id], unslant))
            x0, y0, x1, y1 = bounds(new_paths)
            width = right - left
            leading = base.isupper() and any(
                bounds([accent])[3] > high * 0.7 and bounds([accent])[2] < center - width * 0.12
                for accent in accents
            )
            if leading:
                # Preserve the room to the left for a capital's breathing
                # and accent. This is especially important for Iota and Eta.
                scale = width / (x1 - x0)
                dx = left - scale * x0
            else:
                scale = 1
                dx = center - (x0 + x1) / 2
            rewrite_points(new_paths, lambda x, y: (x * scale + dx, y))
            if leading:
                leading_marks = [accent for accent in accents if bounds([accent])[3] > high * 0.7]
                clear_leading_accents(new_paths, leading_marks, base, slant)
            for accent in accents:
                _, accent_bottom, _, accent_top = bounds([accent])
                if accent_bottom >= high - 17 and not leading:
                    shift = y1 - high
                elif accent_top < 0:
                    shift = y0 - low if low >= -50 else 0
                else:
                    shift = 0
                rewrite_points([accent], lambda x, y: (x, y + shift))
            paths = new_paths + accents
            rewrite_points(paths, lambda x, y: (x + slant * y, y))
            layer.shapes = paths
            for anchor in layer.anchors:
                if anchor.name == "top":
                    anchor.position.y = round(bounds(paths)[3] + 54)
            if not accents:
                raise ValueError(f"Missing accent contours in {glyph.name}")


def refine(font, academic):
    if font.versionMinor >= 31:
        return
    if font.versionMinor < 30:
        raise ValueError("Screenplay 3.030 sources are required for the Greek refinement")
    encoded = encoded_glyphs(font)
    donor = encoded_glyphs(academic)
    # Cyrillic Ge originally shared Gamma. Retain its existing contours when
    # the Greek drawing changes.
    for layer in encoded["Г"].layers:
        layer.shapes = list(clone_paths(layer))
    for character in (*WIDTH_EXPANSION, "Γ", "Θ", "Ξ"):
        draw_base(encoded[character], character, encoded)
    replace_accented_bases(font, donor, encoded, set(WIDTH_EXPANSION) | set(NATIVE_ACCENT_BASES))
    font.versionMinor = 31


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=SOURCES)
    parser.add_argument("--output-dir", type=Path, default=SOURCES)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for style in ("", " Italic"):
        filename = f"Scrupulous-Screenplay{style}.glyphs"
        font = GSFont(args.source_dir / filename)
        academic = GSFont(SOURCES / f"Scrupulous-Academic{style} Variable.glyphs")
        refine(font, academic)
        font.save(args.output_dir / filename)


if __name__ == "__main__":
    main()
