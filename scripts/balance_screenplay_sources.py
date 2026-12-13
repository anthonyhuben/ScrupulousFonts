#!/usr/bin/env python3
"""Balance Screenplay punctuation, symbols, small figures, and light accents."""

import argparse
from math import hypot, radians, tan
from pathlib import Path

from fontTools.misc.transform import Transform
from glyphsLib import GSFont

from balance_academic_sans_weights import adjust_strokes
from expand_screenplay_sources import SOURCES, bounds, clone_paths, encoded_glyphs, new_glyph, rewrite_points
from prepare_academic_sources import OutlinePen, as_path, zero_counter_section
from refine_screenplay_greek import rounded_slab


SUPERSCRIPTS = "⁰¹²³⁴⁵⁶⁷⁸⁹"
SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉"
ADDED_SYMBOLS = "℗℠№∙◦"
# These marks inherited identical outlines at the two ends of the weight axis.
FLAT_MARKS = (
    0x02C8, 0x02CC, 0x030D, 0x030E, 0x031C, 0x0329, 0x032B, 0x0339,
    0x033C, 0x033D, 0x0348, 0x0351, 0x0353, 0x0357, 0x0488, 0x0489,
)


def ellipse(center, width, height):
    x, y = center
    a, b = width / 2, height / 2
    k = 0.5522847498
    pen = OutlinePen()
    pen.moveTo((x + a, y))
    pen.curveTo((x + a, y + k * b), (x + k * a, y + b), (x, y + b))
    pen.curveTo((x - k * a, y + b), (x - a, y + k * b), (x - a, y))
    pen.curveTo((x - a, y - k * b), (x - k * a, y - b), (x, y - b))
    pen.curveTo((x + k * a, y - b), (x + a, y - k * b), (x + a, y))
    pen.closePath()
    return pen.contours[0]


def ring(center, width, height, stroke):
    outer = as_path(ellipse(center, width, height))
    inner = as_path(ellipse(center, width - 2 * stroke, height - 2 * stroke))
    inner.reverse()
    return [outer, inner]


def fit(paths, center_x, baseline, width, height):
    left, bottom, right, top = bounds(paths)
    x_scale = width / (right - left)
    y_scale = height / (top - bottom)
    center = (left + right) / 2
    rewrite_points(paths, lambda x, y: (center_x + (x - center) * x_scale, baseline + (y - bottom) * y_scale))
    return paths


def slab(x, y, width, height):
    return rounded_slab(x - width / 2, y - height / 2, width, height, min(height, width) * 0.26)


def unslant(slant):
    return Transform(1, 0, -slant, 1, 0, 0)


def draw(layer, paths, slant, optical_center):
    for path in paths:
        path.applyTransform(Transform(1, 0, slant, 1, -slant * optical_center, 0))
    layer.shapes = paths


def compact_letter(encoded, master, slant, character, center, bottom, width, height):
    source = encoded[character].layers[master.id]
    paths = list(clone_paths(source, unslant(slant)))
    return fit(paths, center, bottom, width, height)


def lettering_marks(encoded, master, slant, bold):
    # The three enclosed letters share a ring, cap height, and optical weight.
    ring_size = (1060, 1086) if bold else (1036, 1060)
    ring_stroke = 148 if bold else 98
    for sign, letter in zip("©®℗", "CRP", strict=True):
        center_y = 645 if sign == "®" else 594
        layer = encoded[sign].layers[master.id]
        paths = ring((614, center_y), *ring_size, ring_stroke)
        width = 516 if letter == "R" else 526
        inner = compact_letter(encoded, master, slant, letter, 614, center_y - 268, width, 536)
        if inner[0].direction != paths[0].direction:
            for path in inner:
                path.reverse()
        draw(layer, paths + inner, slant, center_y)

    for sign, letters in (("™", "TM"), ("℠", "SM")):
        layer = encoded[sign].layers[master.id]
        paths = compact_letter(encoded, master, slant, letters[0], 350, 712, 432, 535)
        paths += compact_letter(encoded, master, slant, letters[1], 859, 712, 494, 535)
        draw(layer, paths, slant, 979)

    layer = encoded["№"].layers[master.id]
    paths = compact_letter(encoded, master, slant, "N", 409, 0, 678, 1187)
    paths += compact_letter(encoded, master, slant, "o", 963, 670, 326, 512)
    line = slab(963, 548, 344, 92 if bold else 63)
    if line.direction != paths[0].direction:
        line.reverse()
    draw(layer, paths + [line], slant, 462)


def dot_punctuation(encoded, master, slant, bold):
    width, height = (328, 330) if bold else (257, 264)
    # Preserve the old centers and keep dots on their respective baselines.
    for character in ".:;!?…·÷":
        layer = encoded[character].layers[master.id]
        shapes = list(clone_paths(layer, unslant(slant)))
        updated = []
        for path in shapes:
            left, bottom, right, top = bounds([path])
            if (character in "!?" and top > 400) or (character == ";" and bottom < 0):
                updated.append(path)
                continue
            if character == "÷" and right - left > 500:
                updated.append(path)
                continue
            w, h = (244, 254) if bold else (197, 205)
            if character not in "…÷":
                w, h = width, height
            x = (left + right) / 2
            y = (top + bottom) / 2 if character in "·÷" or bottom > 450 else bottom + h / 2
            dot = slab(x, y, w, h)
            if dot.direction != path.direction:
                dot.reverse()
            updated.append(dot)
        draw(layer, updated, slant, 0)

    for character in ",;":
        layer = encoded[character].layers[master.id]
        paths = list(clone_paths(layer, unslant(slant)))
        tail = min(paths, key=lambda path: bounds([path])[1])
        _, _, _, top = bounds([tail])
        target = height - 7
        factor = (target - 40) / (top - 40)
        rewrite_points([tail], lambda x, y: (x, y if y < 40 else 40 + (y - 40) * factor))
        draw(layer, paths, slant, 0)

    middle_dot = encoded["·"].layers[master.id]
    encoded["∙"].layers[master.id].shapes = list(clone_paths(middle_dot))
    bullet = encoded["◦"].layers[master.id]
    size = 485 if bold else 438
    draw(bullet, ring((614, 582), size, size, 117 if bold else 76), slant, 582)

    # Both daggers use the same stem and arm, with rounded typewriter ends.
    for character, arms in (("†", (860,)), ("‡", (860, 445))):
        layer = encoded[character].layers[master.id]
        paths = [slab(614, 690, 188 if bold else 119, 1038)]
        paths += [slab(614, y, 677 if bold else 626, 170 if bold else 111) for y in arms]
        draw(layer, paths, slant, 570)


def diagonal(center_x, bottom, top, run, thickness):
    rise = top - bottom
    offset = thickness * hypot(rise, run) / (2 * rise)
    left, right = center_x - run / 2, center_x + run / 2
    pen = OutlinePen()
    pen.moveTo((left - offset, bottom))
    pen.lineTo((right - offset, top))
    pen.lineTo((right + offset, top))
    pen.lineTo((left + offset, bottom))
    pen.closePath()
    return as_path(pen.contours[0])


def percent_signs(encoded, master, slant, bold):
    # Per mille gets two small lower bowls within the same character cell.
    for character in "%‰":
        per_mille = character == "‰"
        layer = encoded[character].layers[master.id]
        width = (310 if bold else 288) if per_mille else (369 if bold else 345)
        height = (348 if bold else 328) if per_mille else (402 if bold else 382)
        stroke = (102 if bold else 66) if per_mille else (122 if bold else 80)
        centers = [(246 if per_mille else 315, 1007)]
        lower = (646, 1006) if per_mille else (893,)
        centers.extend((x, 186) for x in lower)
        paths = [path for center in centers for path in ring(center, width, height, stroke)]
        stroke = 164 if bold else 113
        slash = diagonal(499 if per_mille else 614, -2, 1193, 511 if per_mille else 619, stroke)
        if slash.direction != paths[0].direction:
            slash.reverse()
        paths.append(slash)
        draw(layer, paths, slant, 594)


def zero_and_small_figures(encoded, master, slant, bold):
    zero = encoded["0"].layers[master.id]
    outer, *_ = clone_paths(zero, unslant(slant))
    left, bottom, right, top = bounds([outer])
    center = complex((left + right) / 2, (bottom + top) / 2)
    width = right - left - 2 * (215 if bold else 139)
    height = top - bottom - 2 * (222 if bold else 143)
    counter = ellipse((center.real, center.imag), width, height)
    slope = 1.13
    distance = (160 if bold else 109) * hypot(1, slope) / 2
    above = as_path(zero_counter_section(counter, center, slope, distance, upper=True))
    below = as_path(zero_counter_section(counter, center, slope, -distance, upper=False))
    if above.direction == outer.direction:
        above.reverse()
        below.reverse()
    draw(zero, [outer, above, below], slant, 0)

    for characters, baseline in ((SUPERSCRIPTS, 520), (SUBSCRIPTS, -360)):
        for character, lining in zip(characters, "0123456789", strict=True):
            source = encoded[lining].layers[master.id]
            target = encoded[character].layers[master.id]
            paths = list(clone_paths(source, unslant(slant)))
            # Scale from baseline so lining overshoots carry over to the small figures.
            left, _, right, _ = bounds(paths)
            scale = 0.65
            center = (left + right) / 2
            rewrite_points(paths, lambda x, y: (614 + (x - center) * scale, baseline + y * scale))
            # Small sizes need slightly more ink than a geometric reduction.
            direction = paths[0].direction
            edge = 6 if bold else 7
            for path in paths:
                adjust_strokes(path, direction * edge, direction * edge)
            draw(target, paths, slant, baseline + 393)


def balance_weight_outliers(encoded, master, slant, bold):
    if bold:
        for code in FLAT_MARKS:
            layer = encoded[chr(code)].layers[master.id]
            paths = list(clone_paths(layer, unslant(slant)))
            for path in paths:
                direction = path.direction
                adjust_strokes(path, direction * 11, direction * (0 if code < 0x0300 else 10))
            draw(layer, paths, slant, 0)
        if not slant:
            # The old bold little yus was compressed more than its regular form.
            layer = encoded["ѧ"].layers[master.id]
            paths = list(clone_paths(layer))
            rewrite_points(paths, lambda x, y: (614 + (x - 614) * 1.10, y))
            layer.shapes = paths

    paragraph = encoded["¶"].layers[master.id]
    paths = list(clone_paths(paragraph, unslant(slant)))
    for path in paths:
        # Bring the thin Bold stems up to the surrounding letter weight.
        adjust_strokes(path, path.direction * (14 if bold else -9), path.direction * (-6 if not bold else 0))
    draw(paragraph, paths, slant, 0)


def balance(font):
    if font.versionMinor >= 32:
        return
    if font.versionMinor < 31:
        raise ValueError("Screenplay 3.031 sources are required for the weight corrections")
    encoded = encoded_glyphs(font)
    # The first four eighths used the old superscript drawings as components.
    # Keep their numerator sizes and placement when the standalone figures change.
    for name in ("oneeighth", "twoeighths", "threeeighths", "foureighths"):
        for layer in font.glyphs[name].layers:
            layer.shapes = list(clone_paths(layer))
    order = list(font.customParameters["glyphOrder"])
    for character in ADDED_SYMBOLS + SUPERSCRIPTS + SUBSCRIPTS:
        if character in encoded:
            continue
        name = f"uni{ord(character):04X}"
        encoded[character] = new_glyph(font, name, character)
        order.append(name)
    font.customParameters["glyphOrder"] = order
    for master in font.masters:
        slant = tan(radians(master.italicAngle))
        bold = master.weightValue > 150
        lettering_marks(encoded, master, slant, bold)
        dot_punctuation(encoded, master, slant, bold)
        percent_signs(encoded, master, slant, bold)
        zero_and_small_figures(encoded, master, slant, bold)
        balance_weight_outliers(encoded, master, slant, bold)
    font.versionMinor = 32


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=SOURCES)
    parser.add_argument("--output-dir", type=Path, default=SOURCES)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for style in ("", " Italic"):
        filename = f"Scrupulous-Screenplay{style}.glyphs"
        font = GSFont(args.source_dir / filename)
        balance(font)
        font.save(args.output_dir / filename)


if __name__ == "__main__":
    main()
