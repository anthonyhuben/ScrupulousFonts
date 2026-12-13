"""Optical weight corrections for the Academic Sans regular and bold masters."""

from math import radians, tan

from fontTools import unicodedata
from fontTools.misc.transform import Transform

from prepare_academic_sources import unit


# Per-edge corrections in unslanted font units, in Regular/Bold order.
# The straight cap stems cluster around 190/290 units, the lowercase
# ascenders around 170/255. Leave round letters their optical compensation.
STEM_CORRECTIONS = {
    "BP": (5, 8),
    "EFR": (5, 0),
    "J": (7, 9),
    "N": (7, 13),
    "HKLT": (-2, -8),
    "rɹ": (-5, -16),
    "ι": (-8, -14),
    "z": (-4, -9),
}
ITALIC_STEM_CORRECTIONS = {
    "AVX": (9, 1),
    "W": (6, 6),
    "N": (13, 12),
    "T": (7, 0),
    "rɹ": (-9, -12),
    "z": (-6, -12),
}
# Match Latin, Greek and Cyrillic letters that share the same construction.
STEM_EQUIVALENTS = dict(zip(
    "ΑАΒВΕЕΗНЈΚКΝΡРΤТΧХΖ",
    "AABBEEHHJKKNPPTTXXZ",
    strict=True,
))

FIGURES = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
SMALL_FIGURE_BASES = (*FIGURES, "plus", "minus", "equal", "parenleft", "parenright")
SUPERSCRIPTS = "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾"
SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎"
OPERATORS = (
    "plus", "minus", "plusminus", "equal", "notequal", "multiply",
    "divide", "less", "greater", "lessequal", "greaterequal", "approxequal",
)


def adjust_strokes(path, x_amount, y_amount, slant=0):
    """Move contour edges without changing point correspondence between masters."""
    nodes = list(path.nodes)
    points = [complex(node.position.x - slant * node.position.y, node.position.y) for node in nodes]
    offsets = {}
    for i, node in enumerate(nodes):
        if node.type == "offcurve":
            continue
        point = points[i]
        before = next((points[i - j] for j in range(1, len(nodes)) if points[i - j] != point), point)
        after = next(
            (points[(i + j) % len(nodes)] for j in range(1, len(nodes)) if points[(i + j) % len(nodes)] != point),
            point,
        )
        incoming = unit(point - before)
        outgoing = unit(after - point)
        # Bisect the two normals. Limit the miter at acute joins and cusps.
        join = incoming + outgoing
        offsets[i] = join * 1j / max(0.75, 1 + (incoming.conjugate() * outgoing).real)

    for i, node in enumerate(nodes):
        if i in offsets:
            normal = offsets[i]
        else:
            # Cubic handles move with their adjacent on-curve points.
            end = (i + 1) % len(nodes)
            normal = offsets[end] if end in offsets else offsets[(i - 1) % len(nodes)]
        dy = normal.imag * y_amount
        node.position.x += normal.real * x_amount + slant * dy
        node.position.y += dy


def balance_letters(font, master, slant, weight_index):
    corrections = {
        character: values[weight_index]
        for group, values in STEM_CORRECTIONS.items()
        for character in group
    }
    if slant:
        for group, values in ITALIC_STEM_CORRECTIONS.items():
            corrections.update(dict.fromkeys(group, values[weight_index]))
        # Italic K, L and F have their own stem widths.
        for character in "KLF":
            corrections.pop(character, None)

    for glyph in font.glyphs:
        if not glyph.unicode:
            continue
        character = chr(int(glyph.unicode, 16))
        base = unicodedata.normalize("NFD", character)[0]
        layer = glyph.layers[master.id]
        if base in "gɡ":
            # Enlarge the two counters while preserving the outer silhouette.
            for path in layer.paths:
                if path.direction == 1 and path.bounds.origin.y < master.xHeight * 0.7:
                    scale_path(path, 1.02 if weight_index == 0 else 1.04, 1.12, slant)
            continue
        amount = corrections.get(STEM_EQUIVALENTS.get(base, base), 0)
        if amount:
            for path in layer.paths:
                y = path.bounds.origin.y
                if y < master.xHeight * 0.95 and y + path.bounds.size.height > master.xHeight * 0.35:
                    # These Arimo forms wind clockwise on the outside.
                    adjust_strokes(path, amount, 0, slant)
        elif "\u05d0" <= character <= "\u05ea" or glyph.name == "aleflamed":
            # Hebrew has horizontal stress and the opposite contour winding.
            for path in layer.paths:
                adjust_strokes(path, (-7, -19)[weight_index], 0, slant)


def scale_path(path, x_scale, y_scale, slant=0):
    unslant = Transform(1, 0, -slant, 1, 0, 0)
    path.applyTransform(unslant)
    bounds = path.bounds
    x, y = bounds.origin
    width, height = bounds.size
    transform = Transform().translate(x + width / 2, y + height / 2)
    transform = unslant.inverse().transform(transform.scale(x_scale, y_scale).translate(
        -x - width / 2, -y - height / 2,
    ))
    path.applyTransform(transform)


def balance_zero(font, master, slant, weight_index):
    layer = font.glyphs["zero"].layers[master.id]
    if weight_index == 0:
        # The lining zero is darker than 6, 8 and 9 at Regular.
        for counter in list(layer.paths)[1:]:
            scale_path(counter, 1.055, 1.05, slant)
    if slant:
        # Center the slashed form in its tabular cell to clear the next glyph.
        for path in layer.paths:
            path.applyTransform(Transform().translate(-108, 0))


def balance_small_figures(font, master):
    encoded = {int(glyph.unicode, 16): glyph for glyph in font.glyphs if glyph.unicode}
    for characters, baseline in ((SUPERSCRIPTS, 530), (SUBSCRIPTS, -380)):
        for character, name in zip(characters, SMALL_FIGURE_BASES, strict=True):
            small = encoded[ord(character)]
            target = small.layers[master.id]
            source = font.glyphs[name].layers[master.id]
            # Keep the optical center of the old Regular drawing at both
            # weights. All the small figures share the lining set's weight gain.
            original = small.layers[font.masters[0].id].bounds
            center = original.origin.x + original.size.width / 2
            bounds = source.bounds
            scale = 0.6
            dx = center - scale * (bounds.origin.x + bounds.size.width / 2)
            paths = [path.clone() for path in source.paths]
            for path in paths:
                path.applyTransform((scale, 0, 0, scale, dx, baseline))
            target.shapes = paths


def balance_punctuation(font, master, weight_index):
    def layer(name):
        return font.glyphs[name].layers[master.id]

    period = layer("period").paths[0].clone()
    diameter = (264, 344)[weight_index]
    for name in ("period", "ellipsis", "colon", "semicolon", "exclam", "question",
                 "exclamdown", "questiondown", "periodcentered", "divide"):
        paths = list(layer(name).paths)
        for i, path in enumerate(paths):
            bounds = path.bounds
            x, y = bounds.origin
            width, height = bounds.size
            if width > 450 or height > 450:
                continue
            size = diameter
            if name in {"exclam", "question", "exclamdown", "questiondown", "periodcentered"}:
                size -= 20
            elif name == "divide":
                size -= 44
            # Keep the baseline and top punctuation aligned, while dots on
            # the math axis stay vertically centered.
            bottom = y if y < 1 else y + height - size
            if name in {"periodcentered", "divide"}:
                bottom = y + (height - size) / 2
            bounds = period.bounds
            factor = size / bounds.size.height
            dot = period.clone()
            dot.applyTransform((
                factor, 0, 0, factor,
                x + (width - size) / 2 - factor * bounds.origin.x,
                bottom - factor * bounds.origin.y,
            ))
            paths[i] = dot
        layer(name).shapes = paths

    for name in ("hyphen", "endash", "emdash", "uni2015", "underscore"):
        for path in layer(name).paths:
            scale_path(path, 1, (136, 193)[weight_index] / path.bounds.size.height)
    for name in ("slash", "backslash", "bar", "brokenbar", "fraction", *OPERATORS):
        for path in layer(name).paths:
            if name == "divide" and path.bounds.size.width < 450:
                continue
            amount = path.direction * (11, 20)[weight_index]
            adjust_strokes(path, amount, amount if name in OPERATORS else 0)


def balance_weights(font):
    for weight_index, master in enumerate(font.masters):
        slant = tan(radians(master.italicAngle))
        balance_letters(font, master, slant, weight_index)
        balance_zero(font, master, slant, weight_index)
        balance_punctuation(font, master, weight_index)
        balance_small_figures(font, master)
