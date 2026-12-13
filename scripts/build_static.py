"""Build the exported static styles from the Scrupulous Glyphs sources."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import compress
from fontTools.varLib.instancer import instantiateVariableFont

from build_collection import build_otc
from build_families import VARIABLE_SOURCE_FAMILIES, source_stems
from build_variable import build_variable_font, prepare_variable_source


STATIC_STYLES = ("Regular", "Italic", "Bold", "BoldItalic")


def build_static_instances(family, font_format, staging, work, variable_dir):
    for stem, suffix in zip(source_stems(family), ("", "-Italic"), strict=True):
        italic = bool(suffix)
        name = f"{family}{suffix}-VariableFont.{font_format}"
        if variable_dir is None:
            variable = work / name
            source = prepare_variable_source(family, stem, work)
            build_variable_font(source, variable, italic=italic)
        else:
            variable = variable_dir / font_format / name

        styles = ("Italic", "BoldItalic") if italic else ("Regular", "Bold")
        with TTFont(variable, recalcTimestamp=False) as font:
            for style, weight in zip(styles, (400, 700), strict=True):
                instance = instantiateVariableFont(
                    font, {"wght": weight}, updateFontNames=True,
                    downgradeCFF2=font_format == "otf", static=True,
                )
                if font_format == "otf":
                    # CFF2 has no naming strings. Restore them in the static CFF1 face.
                    cff = instance["CFF "].cff
                    names = instance["name"]
                    cff.fontNames[0] = names.getDebugName(6)
                    top_dict = cff.topDictIndex[0]
                    top_dict.FamilyName = names.getDebugName(1)
                    top_dict.FullName = names.getDebugName(4)
                    top_dict.Weight = "Bold" if weight == 700 else "Regular"
                    top_dict.ItalicAngle = instance["post"].italicAngle
                instance.save(staging / f"{family}-{style}.{font_format}")


def build_static_fonts(font_format, families, *, variable_dir=None):
    root = Path(__file__).resolve().parents[1]
    fonts_dir = root / "fonts"
    output_dir = fonts_dir / font_format
    output_dir.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=output_dir) as temporary_dir:
        staging = Path(temporary_dir)
        work = staging / "work"
        work.mkdir()
        for family in families:
            if family in VARIABLE_SOURCE_FAMILIES.values():
                build_static_instances(family, font_format, staging, work, variable_dir)
                continue

            for stem in source_stems(family):
                source = root / "sources" / f"{stem}.glyphs"
                subprocess.run(
                    [
                        sys.executable, "-m", "fontmake",
                        "-g", str(source),
                        "-i", "-o", font_format,
                        "--master-dir", "{tmp}",
                        "--instance-dir", "{tmp}",
                        "--output-dir", temporary_dir,
                    ],
                    check=True,
                )

        outputs = sorted(staging.glob(f"*.{font_format}"))
        if font_format == "otf":
            for family in families:
                faces = [staging / f"{family}-{style}.otf" for style in STATIC_STYLES]
                collection = staging / f"{family}.otc"
                build_otc(faces, collection)
                outputs.append(collection)
        elif font_format == "ttf":
            web_fonts = []
            for output in outputs:
                web_font = output.with_suffix(".woff2")
                compress(output, web_font)
                web_fonts.append(web_font)
            outputs.extend(web_fonts)

        for output in outputs:
            format_dir = fonts_dir / output.suffix.removeprefix(".")
            format_dir.mkdir(exist_ok=True)
            output.replace(format_dir / output.name)
