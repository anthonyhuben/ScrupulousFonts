#!/usr/bin/env python3
"""Fit Screenplay's Cyrillic and related Latin forms to the native slab design."""

import argparse
from math import radians, tan
from pathlib import Path

from fontTools import unicodedata
from fontTools.misc.transform import Transform
from glyphsLib import GSFont

from balance_academic_sans_weights import adjust_strokes
from expand_screenplay_sources import (
    SOURCES, accent_class, bounds, box_area, clone_paths, compose, encoded_glyphs,
    rewrite_points, set_anchor,
)
from refine_screenplay_greek import ink_spans, rounded_slab


# Source letter, horizontal reflection, vertical reflection, and optional
# target width. A target width keeps the x-height forms from inheriting a
# capital's full width while retaining the native outline's serif treatment.
SHARED = {
    "Г": ("Γ", False, False, None),
    "И": ("N", True, False, None),
    "Я": ("R", True, False, None),
    "м": ("M", False, False, (1060, 1094)),
    "ə": ("e", True, True, (893, 923)),
    "ә": ("e", True, True, (893, 923)),
    "ɛ": ("ε", False, False, None),
    "н": ("H", False, False, (962, 1022)),
}
UPRIGHT_SHARED = {
    "г": ("Γ", False, False, (830, 869)),
    "и": ("N", True, False, (995, 1040)),
    "п": ("∏", False, False, (936, 981)),
    "т": ("T", False, False, (886, 955)),
    "я": ("R", True, False, (943, 995)),
}
ITALIC_SHARED = {
    "и": ("u", False, False, None),
    "п": ("n", False, False, None),
    "т": ("m", False, False, (1096, 1112)),
}

# Percentage of the former ink width, followed by the Regular/Bold
# x and y edge adjustments in font units.
BODY_FITS = {
    **dict.fromkeys("зэє", (1.16, (0, 11), (5, 15))),
    **dict.fromkeys("г", (1.13, (1, 13), (5, 14))),
    **dict.fromkeys("бв", (1.10, (0, 6), (4, 10))),
    **dict.fromkeys("БЗ", (1.10, (-1, 3), (3, 11))),
    **dict.fromkeys("ЬЪьъ", (1.08, (0, 6), (5, 12))),
    **dict.fromkeys("ДЛдлљ", (1.04, (3, 7), (5, 11))),
    **dict.fromkeys("жЖфФЮю", (1.02, (1, 12), (5, 14))),
    **dict.fromkeys("ЭЄƏӘ", (1.02, (0, 8), (4, 13))),
    **dict.fromkeys("кчЧњђћџ", (1.06, (0, 5), (4, 9))),
    **dict.fromkeys("щш", (1.0, (0, 9), (2, 10))),
    **dict.fromkeys("яцыЫ", (1.04, (0, 5), (4, 9))),
    **dict.fromkeys("ҒҖҘҙҠҡҚқҜҝҞҟҢңҪҫҮүҰұҲҳҶҷҺһӃӄӇӈӋӌӔ", (1.05, (0, 6), (4, 9))),
    **dict.fromkeys("ӀӏѢѣѪ", (1.025, (0, 5), (3, 9))),
    **dict.fromkeys("җғӷӕӻӾѠѡѧѫѬѭԔԙԝԪԫ", (1.025, (0, 12), (4, 14))),
    **dict.fromkeys("ɣʒ", (1.075, (0, 10), (3, 11))),
}


def frame(layer):
    slant = tan(radians(layer.master.italicAngle))
    return Transform(1, 0, -slant, 1, 0, 0)


def register(layer, paths):
    unslant = frame(layer)
    old = list(clone_paths(layer, unslant))
    left, bottom, right, top = bounds(paths)
    old_left, old_bottom, old_right, old_top = bounds(old)
    center_shift = (left + right - old_left - old_right) / 2
    for anchor in layer.anchors:
        x, y = unslant.transformPoint(anchor.position)
        x += center_shift
        if anchor.name == "top":
            y += top - old_top
        elif anchor.name in {"bottom", "cedilla", "ogonek"}:
            y += bottom - old_bottom
        set_anchor(layer, anchor.name, *unslant.inverse().transformPoint((x, y)))
    for path in paths:
        path.applyTransform(unslant.inverse())
    layer.shapes = paths


def fit_body(paths, fit, bold, *, limit=1132):
    width_factor, horizontal, vertical = fit
    left, bottom, right, top = bounds(paths)
    center = (left + right) / 2
    scale = min(width_factor, limit / (right - left))
    direction = max(paths, key=box_area).direction
    rewrite_points(paths, lambda x, y: (center + (x - center) * scale, y))
    for path in paths:
        adjust_strokes(path, direction * horizontal[bold], direction * vertical[bold])
    low, high = bounds(paths)[1::2]
    y_scale = (top - bottom) / (high - low)
    rewrite_points(paths, lambda x, y: (x, bottom + (y - low) * y_scale))
    return paths


def shared(letter, reference, layer, encoded, bold):
    name, mirror_x, mirror_y, widths = reference
    source = encoded[name].layers[layer.associatedMasterId]
    paths = list(clone_paths(source, frame(layer)))
    left, bottom, right, top = bounds(paths)
    center = (left + right) / 2
    x_scale = (widths[bold] / (right - left)) if widths else 1
    height = layer.master.xHeight if name.isupper() or name == "∏" else top - bottom
    # Lowercase forms drawn from capitals sit on the baseline.
    from_cap = letter.islower() and (name.isupper() or name == "∏")
    y_scale = height / (top - bottom) if from_cap else 1

    def place(x, y):
        x = right + left - x if mirror_x else x
        y = top + bottom - y if mirror_y else y
        return center + (x - center) * x_scale, (y - bottom) * y_scale if from_cap else y

    rewrite_points(paths, place)
    # A change in winding matters when the shared bowl receives a crossbar.
    if mirror_x != mirror_y:
        for path in paths:
            path.reverse()
    return paths


def slab(x, bottom, width, height):
    return rounded_slab(x - width / 2, bottom, width, height, min(width, height) * 0.23)


def upturned_ge(layer, letter, bold):
    capital = letter.isupper()
    height = layer.master.capHeight if capital else layer.master.xHeight
    center = (layer.width + frame(layer).yx * height) / 2
    stroke = 208 if bold else 130
    rail = 191 if bold else 129
    stem = center - (241 if capital else 200)
    right = center + (410 if capital else 357)
    left = stem - (220 if capital else 173)
    spur = 226 if capital else 199
    return [
        slab(stem, 0, 516 if capital else 454, rail),
        slab(stem, rail / 2, stroke, height - rail),
        slab((left + right) / 2, height - rail, right - left, rail),
        slab(right - stroke * 0.44, height - rail / 2, stroke * 0.88, spur + rail / 2),
    ]


def squared_cyrillic(layer, letter, bold):
    height = layer.master.capHeight if letter.isupper() else layer.master.xHeight
    center = (layer.width + frame(layer).yx * height) / 2
    stroke = 207 if bold else 130
    rail = 191 if bold else 129
    span = 722 if letter in "ШЩшщ" else 642
    stems = [center - span / 2, center + span / 2]
    if letter in "ШЩшщ":
        stems.insert(1, center)
    paths = [slab(center, 0, span + stroke, rail)]
    for x in stems:
        paths.append(slab(x, rail * 0.35, stroke, height - rail * 0.35))
        paths.append(slab(x, height - rail, stroke + (82 if bold else 100), rail))
    if letter in "ЦЩцщ":
        tail = 283 if letter.isupper() else 266
        paths.append(slab(stems[-1] + 28, -tail, stroke * 0.83, tail + rail * 0.52))
    return paths


def barred_o(encoded, layer, character, bold):
    base = "O" if character.isupper() else "o"
    paths = list(clone_paths(encoded[base].layers[layer.associatedMasterId], frame(layer)))
    _, bottom, _, top = bounds(paths)
    center = (top + bottom) / 2
    left, right = ink_spans(paths, center)
    x0 = sum(left) / 2
    x1 = sum(right) / 2
    thickness = 177 if bold else 115
    bar = slab((x0 + x1) / 2, center - thickness / 2, x1 - x0, thickness)
    if bar.direction != max(paths, key=box_area).direction:
        bar.reverse()
    return paths + [bar]


def revise_letters(font, encoded):
    italic = bool(font.masters[0].italicAngle)
    references = {**SHARED, **(ITALIC_SHARED if italic else UPRIGHT_SHARED)}
    squared = "ЦШЩ" if italic else "ЦШЩцшщ"
    redraws = set(references) | set(squared) | set("ӨөҐґ")
    corrections = BODY_FITS.keys() - redraws
    for letter in sorted(redraws | corrections):
        for layer in encoded[letter].layers:
            bold = layer.master.weightValue > 150
            if letter in references:
                paths = shared(letter, references[letter], layer, encoded, bold)
            elif letter in squared:
                paths = squared_cyrillic(layer, letter, bold)
            elif letter in "Ґґ":
                paths = upturned_ge(layer, letter, bold)
            elif letter in "Өө":
                paths = barred_o(encoded, layer, letter, bold)
            else:
                original = list(clone_paths(layer, frame(layer)))
                paths = fit_body(original, BODY_FITS[letter], bold)
                if letter == "Д" or (letter == "д" and not italic):
                    # The two feet sit at the same depth as the new tse and shcha.
                    depth = 283 if letter.isupper() else 266
                    scale = depth / -bounds(paths)[1]
                    rewrite_points(paths, lambda x, y: (x, y * scale if y < 0 else y))
            register(layer, paths)

    if italic:
        # Serbian and Macedonian italics keep their contrasting constructions.
        for letter in "бгдпсш":
            alternate = font.glyphs[f"uni{ord(letter):04X}.loclSRB"]
            for layer in alternate.layers:
                paths = list(clone_paths(layer, frame(layer)))
                fit_body(paths, (1.04, (0, 5), (3, 7)), layer.master.weightValue > 150)
                register(layer, paths)
    return redraws | corrections


def repair_composites(font, encoded, revised):
    for letter, glyph in encoded.items():
        base, *marks = unicodedata.normalize("NFD", letter)
        if base not in revised or not marks or not all(mark in encoded and accent_class(mark) for mark in marks):
            continue
        for layer in glyph.layers:
            if len(layer.components) and layer.components[0].name == encoded[base].name:
                compose(layer, encoded[base], [(mark, encoded[mark]) for mark in marks])
    # Ukrainian yi uses a dotless stem beneath its two dots.
    for layer in encoded["ї"].layers:
        compose(layer, font.glyphs["idotless"], [("\u0308", encoded["\u0308"])])
    ccmp = font.features["ccmp"]
    ccmp.code += (
        "\nsub uni0456' @ScrupulousTopMarks by idotless;"
        "\nsub uni0458' @ScrupulousTopMarks by dotlessj;\n"
    )


def refine(font):
    if font.versionMinor >= 33:
        return
    if font.versionMinor < 32:
        raise ValueError("Screenplay 3.032 sources are required for the letter refinements")
    encoded = encoded_glyphs(font)
    revised = revise_letters(font, encoded)
    repair_composites(font, encoded, revised)
    font.versionMinor = 33


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=SOURCES)
    parser.add_argument("--output-dir", type=Path, default=SOURCES)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for style in ("", " Italic"):
        filename = f"Scrupulous-Screenplay{style}.glyphs"
        font = GSFont(args.source_dir / filename)
        refine(font)
        font.save(args.output_dir / filename)


if __name__ == "__main__":
    main()
