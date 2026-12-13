#!/usr/bin/env python3
"""Fit multilingual outlines from the Scrupulous sources to Screenplay."""

import argparse
from math import radians, tan
from pathlib import Path

from fontTools import unicodedata
from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from glyphsLib import GSFont
from glyphsLib.classes import GSAnchor, GSComponent, GSGlyph, GSLayer, GSPath
from glyphsLib.types import Point as GlyphsPoint, Transform as GlyphsTransform

from balance_academic_sans_weights import adjust_strokes
from prepare_academic_sans_sources import resize_height
from prepare_academic_sources import OutlinePen, as_path


SOURCES = Path(__file__).resolve().parents[1] / "sources"
LANGUAGE_BLOCKS = (
    (0x0100, 0x02AF),  # Latin Extended-A and B, IPA Extensions
    (0x0370, 0x052F),  # Greek and Coptic, Cyrillic and Cyrillic Supplement
    (0x05B0, 0x05F4),  # Hebrew letters, vowels and punctuation
    (0x1E00, 0x1FFF),  # Latin Extended Additional, Greek Extended
)
EXTRA_CHARACTERS = "ʻʼˈˌːˑ˥˦˧˨˩€₴₽₸₪"
IPA_LENGTH_AND_TONE = "ːˑ˥˦˧˨˩"
SERBIAN_ITALICS = "бгдпсш"
DONOR_NOTICES = (
    "Copyright 2026 The Tinos Project Authors (https://github.com/googlefonts/tinos).",
    "Newsreader (c) 2020 The Newsreader Project Authors.",
    "Readerly and Libron (c) 2026 Nico Verbruggen.",
    "Copyright 2018 The Crimson Pro Project Authors.",
)

# Where scripts use the same letterform, reuse Screenplay's actual drawing.
SHARED_FORMS = {
    **dict(zip("ΑΒΕΖΗΙΚΜΝΟΡΤΥΧο", "ABEZHIKMNOPTYXo", strict=True)),
    **dict(zip("АВЕКМНОРСТУХІЈЅаеорсухіјѕ", "ABEKMHOPCTYXIJSaeopcyxijs", strict=True)),
    "Π": "∏",
    "П": "∏",
    "Σ": "∑",
    "Г": "Γ",
}

ACCENT_ANCHORS = {
    202: "cedilla", 216: "horn", 220: "bottom", 230: "top", 232: "top", 240: "bottom",
}
HEBREW_ANCHORS = {
    "Anchor2": "hebrewHolam",
    "Anchor5": "hebrewShin",
    "Anchor7": "hebrewDagesh",
    "Anchor9": "hebrewTop",
    "Anchor10": "hebrewHigh",
    "Anchor12": "hebrewVowel",
    "Anchor13": "hebrewBelow",
}


def encoded_glyphs(font):
    return {
        chr(int(value, 16)): glyph
        for glyph in font.glyphs if glyph.export
        for value in glyph.unicodes
    }


def clone_paths(layer, transform=Transform()):
    """Resolve donor components without reordering points between weights."""
    for shape in layer.shapes:
        if isinstance(shape, GSPath):
            path = shape.clone()
            path.applyTransform(transform)
            yield path
        else:
            parent = layer.parent.parent.glyphs[shape.name].layers[layer.associatedMasterId]
            yield from clone_paths(parent, transform.transform(shape.transform))


def bounds(paths):
    pen = BoundsPen(None)
    for path in paths:
        path.draw(pen)
    return pen.bounds


def box_area(path):
    left, bottom, right, top = bounds([path])
    return (right - left) * (top - bottom)


def rewrite_points(paths, transform):
    for path in paths:
        for node in path.nodes:
            node.position.x, node.position.y = transform(*node.position)


def component(glyph, transform=Transform()):
    shape = GSComponent(glyph.name, transform=GlyphsTransform(*transform))
    shape.alignment = -1
    return shape


def new_glyph(font, name, character=None, *, mark=False):
    glyph = GSGlyph(name)
    if character:
        glyph.unicode = f"{ord(character):04X}"
    if mark:
        glyph.category, glyph.subCategory = "Mark", "Nonspacing"
    for master in font.masters:
        layer = GSLayer()
        layer.layerId = layer.associatedMasterId = master.id
        layer.width = 0 if mark else font.glyphs["n"].layers[master.id].width
        glyph.layers.append(layer)
    font.glyphs.append(glyph)
    return glyph


def set_anchor(layer, name, x, y):
    layer.anchors.append(GSAnchor(name, GlyphsPoint(round(x), round(y))))


def accent_class(character):
    if unicodedata.category(character) == "Me":
        return "overlay"
    if character == "\u0328":
        return "ogonek"
    return ACCENT_ANCHORS.get(unicodedata.combining(character))


def fit_accent(source, layer, character, donor_slant, slant):
    paths = list(clone_paths(source, Transform(1, 0, -donor_slant, 1, 0, 0)))
    left, bottom, right, top = bounds(paths)
    anchor = accent_class(character)
    x_scale, y_scale = 0.78, 0.76
    if anchor == "horn":
        # The horn grows out of the right shoulder of O and U.
        dx, dy = -left * 0.72 - 55, -bottom * 0.72 - 55
    elif anchor == "overlay":
        x_scale = min(x_scale, 1100 / (right - left))
        y_scale = min(y_scale, 1230 / (top - bottom))
        dx, dy = -(left + right) * x_scale / 2, -(bottom + top) * y_scale / 2
    elif anchor in {"bottom", "cedilla", "ogonek"}:
        dx, dy = -(left + right) * 0.39, -top * 0.76 - 100
    else:
        dx, dy = -(left + right) * 0.39, -bottom * 0.76 + 102

    def place(x, y):
        new_y = y * y_scale + dy
        return x * x_scale + dx + slant * new_y, new_y

    rewrite_points(paths, place)
    if any(node.type == "qcurve" for path in paths for node in path.nodes):
        # The static CFF build's overlap filter needs cubic segments.
        pen = OutlinePen()
        for path in paths:
            path.draw(pen)
        paths = [as_path(contour) for contour in pen.contours]
    layer.shapes = paths
    set_anchor(layer, f"_{anchor}", 0, 0)
    _, low, _, high = bounds(paths)
    if anchor == "top":
        set_anchor(layer, anchor, slant * high, high + 54)
    elif anchor == "bottom":
        set_anchor(layer, anchor, slant * low, low - 54)


def fit_hebrew_mark(source, layer, character, donor_slant, slant):
    if character in "\u05ba\u05c2":
        base = "holam" if character == "\u05ba" else "shindot"
        source = source.parent.parent.glyphs[base].layers[source.associatedMasterId]
    attachment = next(anchor for anchor in source.anchors if anchor.name.startswith("_"))
    x, y = attachment.position
    name = HEBREW_ANCHORS[attachment.name[1:]]
    if character == "\u05bd":
        name = "hebrewMeteg"
    if character == "\u05c2":
        name = "hebrewSin"
    transform = Transform(0.83, 0, 0.83 * (slant - donor_slant), 0.83, 0, 0).translate(-x, -y)
    layer.shapes = list(clone_paths(source, transform))
    set_anchor(layer, f"_{name}", 0, 0)


def set_hebrew_anchors(layer, source, place, donor):
    for anchor in source.anchors:
        name = HEBREW_ANCHORS.get(anchor.name)
        if name:
            set_anchor(layer, name, *place(*anchor.position))
        if anchor.name == "Anchor12":
            x, y = anchor.position
            set_anchor(layer, "hebrewMeteg", *place(x + 350, y))

    if source.parent.name == "shin":
        x, y = donor.glyphs["shindot"].layers[source.associatedMasterId].anchors["_Anchor5"].position
        for form, name in (("shinshindot", "hebrewShin"), ("shinsindot", "hebrewSin")):
            mark_component = donor.glyphs[form].layers[source.associatedMasterId].components[1]
            mark_x, mark_y = mark_component.transform[4:6]
            set_anchor(layer, name, *place(mark_x + x, mark_y + y))
    elif source.parent.name == "vav":
        holam = donor.glyphs["vavholam"].layers[source.associatedMasterId].components[1]
        layer.anchors["hebrewHolam"].position.x = round(place(holam.transform[4], 1300)[0])

    dagesh = donor.glyphs[source.parent.name + "dagesh"]
    if dagesh:
        point = dagesh.layers[source.associatedMasterId].components[-1]
        x, y = point.transform[4:6]
        mark = donor.glyphs["dagesh"].layers[source.associatedMasterId].anchors["_Anchor7"]
        set_anchor(layer, "hebrewDagesh", *place(x + mark.position.x, y + mark.position.y))


def fit_letter(source, layer, character, master, donor_master, weight_index):
    donor = source.parent.parent
    donor_slant = tan(radians(donor_master.italicAngle))
    slant = tan(radians(master.italicAngle))
    unslant = Transform(1, 0, -donor_slant, 1, 0, 0)
    paths = list(clone_paths(source, unslant))
    left, _, right, _ = bounds(paths)
    hebrew = unicodedata.script(character) == "Hebr"
    capital = character.isupper()
    # Cap the width of wide forms such as Ж and ש, preserving smaller letters'
    # proportions. Leave room for the stroke correction at each edge.
    scale = min(0.86 if capital else 0.94, 1090 / (right - left))
    if hebrew:
        scale = min(0.97, 1090 / (right - left))
    cell_center = layer.width / 2
    optical_center = master.capHeight / 2 if hebrew or capital else master.xHeight / 2
    dx = cell_center - (left + right) * scale / 2 - slant * optical_center
    if capital:
        old_heights = (-442, 0, donor_master.capHeight)
        new_heights = (-388, 0, master.capHeight)
    else:
        old_heights = (-442, 0, donor_master.xHeight, 1421)
        new_heights = (-388, 0, master.xHeight, 1312)

    def place_unslanted(x, y):
        if hebrew:
            new_y = y * 0.92
        elif y > old_heights[-1]:
            new_y = new_heights[-1] + (y - old_heights[-1]) * 0.72
        else:
            new_y = resize_height(y, old_heights, new_heights)
        return x * scale + dx, new_y

    rewrite_points(paths, place_unslanted)
    if hebrew:
        # Hebrew carries its weight in its horizontal strokes.
        x_amount, y_amount = (8, -12) if weight_index == 0 else (12, -22)
    elif character in IPA_LENGTH_AND_TONE:
        # Length and tone signs retain their pitch positions across the axis.
        x_amount, y_amount = (0, 0) if weight_index == 0 else (13, 9)
    else:
        target_stem = (130, 218)[weight_index]
        if capital:
            reference_stem = (193, 295 if slant else 315)[weight_index]
        else:
            reference_stem = (166, 268 if slant else 289)[weight_index]
        x_amount = (target_stem - reference_stem * scale) / 2
        # Keep small marks and serifs from disappearing when thinning the body.
        x_amount = max(-18, min(17, x_amount))
        y_amount = (15, 24)[weight_index]

    # Donor letters use either winding convention. The largest contour is
    # exterior, so its direction fixes the sign for every contour.
    # The Regular U+052C has a tight join at its left descender. Offsetting
    # this join opens a corner that Glyphs would erase at only one weight.
    length_or_tone = character in IPA_LENGTH_AND_TONE
    if (unicodedata.category(character).startswith("L") or length_or_tone) and character != "Ԭ":
        outside = max(paths, key=box_area)
        direction = outside.direction
        _, low, _, high = bounds(paths)
        top_line = master.capHeight if capital else master.xHeight
        for path in paths:
            _, bottom, _, top = bounds([path])
            if length_or_tone or (top > -90 and bottom < top_line - 110):
                adjust_strokes(path, direction * x_amount, direction * y_amount)
        _, new_low, _, new_high = bounds(paths)
        # Return the extrema to their original positions after thickening the edges.
        y_scale = (high - low) / (new_high - new_low)
        rewrite_points(paths, lambda x, y: (x, low + (y - new_low) * y_scale))
    rewrite_points(paths, lambda x, y: (x + slant * y, y))
    layer.shapes = paths

    def place_anchor(x, y):
        x, new_y = place_unslanted(x - donor_slant * y, y)
        return x + slant * new_y, new_y

    if hebrew:
        set_hebrew_anchors(layer, source, place_anchor, donor)
    elif unicodedata.category(character).startswith("L"):
        l, b, r, t = bounds(paths)
        set_anchor(layer, "top", (l + r) / 2 + slant * (t - b) / 2, t)
        set_anchor(layer, "bottom", (l + r) / 2 - slant * (t - b) / 2, min(b, 0))
        set_anchor(layer, "cedilla", (l + r) / 2, min(b, 0))
        set_anchor(layer, "ogonek", r - 118, min(b, 0))
        set_anchor(layer, "horn", r - 57, master.xHeight * 0.83)


def compose(layer, base, marks):
    base_layer = base.layers[layer.associatedMasterId]
    shapes = [component(base)]
    anchors = {anchor.name: tuple(anchor.position) for anchor in base_layer.anchors}
    left, low, right, high = bounds(list(clone_paths(base_layer)))
    anchors.setdefault("top", ((left + right) / 2, high))
    anchors.setdefault("bottom", ((left + right) / 2, min(0, low)))
    anchors.setdefault("horn", (right - 55, high - 130))
    stacked_top = sum(accent_class(character) == "top" for character, _ in marks) > 1
    for character, glyph in marks:
        mark = glyph.layers[layer.associatedMasterId]
        key = accent_class(character)
        attach = mark.anchors[f"_{key}"]
        if attach is None:
            return False
        fallback = "bottom" if key in {"cedilla", "ogonek"} else key
        x, y = anchors.get(key, anchors[fallback])
        mark_x, mark_y = attach.position
        scale = Transform()
        if stacked_top and key == "top":
            scale = scale.scale(0.82, 0.56)
        transform = Transform().translate(x, y).transform(scale).translate(-mark_x, -mark_y)
        shapes.append(component(glyph, transform))
        if key in {"top", "bottom"}:
            _, mark_low, _, mark_high = bounds(list(clone_paths(mark, transform)))
            if key == "top":
                anchors[key] = (x, mark_high + 36)
            else:
                anchors[key] = (x, mark_low - 36)
    layer.shapes = shapes
    for name, (x, y) in anchors.items():
        set_anchor(layer, name, x, y)
    return True


def use_shared_form(glyph, base):
    for layer in glyph.layers:
        source = base.layers[layer.associatedMasterId]
        layer.shapes = [component(base)]
        for anchor in source.anchors:
            set_anchor(layer, anchor.name, *anchor.position)


def anchor_cyrillic_letters(encoded):
    for character, glyph in encoded.items():
        if unicodedata.script(character) != "Cyrl" or not unicodedata.category(character).startswith("L"):
            continue
        for layer in glyph.layers:
            master = layer.master
            y = (master.capHeight if character.isupper() else master.xHeight) / 2
            set_anchor(layer, "overlay", layer.width / 2, y)


def add_language_layout(font, new_glyphs, italic, localized):
    languages = font.featurePrefixes["Languagesystems"]
    for script in ("grek", "cyrl", "hebr"):
        declaration = f"languagesystem {script} dflt;"
        if declaration not in languages.code:
            languages.code += f"\n{declaration}"
    if localized:
        feature = font.features["locl"]
        for language in ("SRB", "MKD"):
            declaration = f"languagesystem cyrl {language};"
            if declaration not in languages.code:
                languages.code += f"\n{declaration}"
            feature.code += f"\nscript cyrl;\nlanguage {language} exclude_dflt;\n" + "\n".join(
                f"sub {base.name} by {variant.name};" for base, variant in localized.items()
            )
    top_marks = sorted(
        glyph.name for char, glyph in new_glyphs.items()
        if glyph.category == "Mark" and accent_class(char) == "top"
    )
    if top_marks:
        feature = font.features["ccmp"]
        marker = "@ScrupulousTopMarks = ["
        feature.code = feature.code.replace(marker, f"{marker}{' '.join(top_marks)} ", 1)
    if italic:
        # The existing class drives uppercase mark selection in this face.
        caps = set(font.classes["Uppercase"].code.split())
        caps.update(glyph.name for char, glyph in new_glyphs.items() if char.isupper())
        original_order = font.classes["Uppercase"].code.split()
        font.classes["Uppercase"].code = " ".join(original_order + sorted(caps.difference(original_order)))


def expand(font, academic, novel):
    encoded = encoded_glyphs(font)
    donor = encoded_glyphs(academic)
    novel_glyphs = encoded_glyphs(novel)
    characters = {char for char in donor if any(lo <= ord(char) <= hi for lo, hi in LANGUAGE_BLOCKS)}
    characters.update(set(EXTRA_CHARACTERS) & donor.keys())
    marks = {
        part for char in characters for part in unicodedata.normalize("NFD", char)[1:]
        if accent_class(part) and part in donor
    }
    marks.update(
        char for char in donor if 0x0300 <= ord(char) <= 0x0362 and accent_class(char)
    )
    marks.update(char for char in characters if unicodedata.category(char).startswith("M"))
    characters.difference_update(marks)
    targets = sorted(marks - encoded.keys()) + sorted(
        characters - encoded.keys(), key=lambda c: (len(unicodedata.normalize("NFD", c)), c),
    )
    italic = bool(font.masters[0].italicAngle)
    order = list(font.customParameters["glyphOrder"])
    for char in targets:
        glyph = new_glyph(font, f"uni{ord(char):04X}", char, mark=char in marks)
        encoded[char] = glyph
        order.append(glyph.name)
        if char in SHARED_FORMS:
            use_shared_form(glyph, encoded[SHARED_FORMS[char]])
            continue
        base, *accents = unicodedata.normalize("NFD", char)
        script = unicodedata.script(char)
        should_compose = (
            accents and script in {"Latn", "Cyrl"} and base in encoded
            and all(accent_class(mark) and mark in encoded for mark in accents)
        )
        stem = encoded.get(base)
        if should_compose and any(accent_class(mark) == "top" for mark in accents):
            if base in "ij":
                stem = font.glyphs["idotless" if base == "i" else "dotlessj"]

        for index, (layer, master, reference) in enumerate(zip(glyph.layers, font.masters, academic.masters, strict=True)):
            slant = tan(radians(master.italicAngle))
            source = donor[char].layers[reference.id]
            if should_compose and compose(layer, stem, [(mark, encoded[mark]) for mark in accents]):
                continue
            if char in marks:
                donor_slant = tan(radians(reference.italicAngle))
                if script == "Hebr":
                    fit_hebrew_mark(source, layer, char, donor_slant, slant)
                else:
                    if char in "\u0309\u031b":
                        source = novel_glyphs[char].layers[novel.masters[index].id]
                        donor_slant = tan(radians(novel.masters[index].italicAngle))
                    fit_accent(source, layer, char, donor_slant, slant)
            else:
                fit_letter(source, layer, char, master, reference, index)

    localized = {}
    if italic:
        for char in SERBIAN_ITALICS:
            name = f"uni{ord(char):04X}.loclSRB"
            if font.glyphs[name] is not None:
                continue
            glyph = new_glyph(font, name)
            reference = academic.glyphs[name]
            for index, (layer, master, donor_master) in enumerate(zip(
                glyph.layers, font.masters, academic.masters, strict=True,
            )):
                fit_letter(reference.layers[donor_master.id], layer, char, master, donor_master, index)
            order.append(name)
            localized[encoded[char]] = glyph

    if targets or localized:
        add_language_layout(font, {char: encoded[char] for char in targets}, italic, localized)
        anchor_cyrillic_letters(encoded)
    font.customParameters["glyphOrder"] = order
    font.versionMinor = max(font.versionMinor, 30)
    for notice in DONOR_NOTICES:
        if notice not in font.copyright:
            font.copyright += f"\n{notice}"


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
        novel = GSFont(SOURCES / f"Scrupulous-Novel{style} Variable.glyphs")
        expand(font, academic, novel)
        font.save(args.output_dir / filename)


if __name__ == "__main__":
    main()
