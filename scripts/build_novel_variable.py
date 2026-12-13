"""Load Novel's variable Glyphs sources with their OpenType positioning."""

from glyphsLib import GSFont


def load_novel_source(source):
    font = GSFont(source)
    prefix = next(prefix for prefix in font.featurePrefixes if prefix.name == "Positioning lookups")
    prefix.code = source.with_suffix(".fea").read_text(encoding="utf-8")

    # Glyphs can edit the masters with these features disabled. The build
    # enables them once the variable OpenType positioning is available.
    for feature in font.features:
        if feature.name in {"kern", "mark", "mkmk"}:
            feature.disabled = False
    return font
