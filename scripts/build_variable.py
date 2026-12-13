"""Build Scrupulous variable fonts and CFF2 OpenType collections."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.otlLib.builder import buildStatTable
from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import compress
from glyphsLib import to_designspace

from build_collection import build_otc
from build_families import family_parser, selected_families, source_stems
from build_sources import ACADEMIC_UPRIGHT_STEMS, SOURCE_LOADERS, condition_academic_marks, load_source


FONTMAKE_FORMATS = {".otf": "variable-cff2", ".ttf": "variable"}


def stage_designspace(family, source, directory):
    font = load_source(family, source)
    designspace = to_designspace(font, write_skipexportglyphs=True, minimal=True)
    if source.stem in ACADEMIC_UPRIGHT_STEMS:
        condition_academic_marks(designspace)
    directory.mkdir()
    for master in designspace.sources:
        master.path = str(directory / master.filename)
        master.font.save(master.path)
    path = directory / source.with_suffix(".designspace").name
    designspace.write(path)
    return path


def build_variable_font(source, output, *, italic):
    if source.suffix == ".designspace":
        source_args = ["-m", str(source)]
    else:
        source_args = ["-g", str(source), "--master-dir", "{tmp}"]
    subprocess.run(
        [
            sys.executable, "-m", "fontmake",
            *source_args,
            "-o", FONTMAKE_FORMATS[output.suffix],
            "--output-path", str(output),
        ],
        check=True,
    )

    if italic:
        italic_style = dict(name="Italic", value=1)
    else:
        italic_style = dict(name="Roman", value=0, linkedValue=1, flags=0x2)

    # The sources provide named instances but omit STAT style links.
    with TTFont(output, recalcTimestamp=False) as font:
        buildStatTable(
            font,
            [
                dict(
                    tag="wght",
                    name="Weight",
                    values=[
                        dict(name="Regular", value=400, linkedValue=700, flags=0x2),
                        dict(name="Bold", value=700),
                    ],
                ),
                dict(tag="ital", name="Italic", values=[italic_style]),
            ],
            elidedFallbackName="Regular",
        )
        font.save(output)


def prepare_variable_source(family, stem, work):
    source = Path(__file__).resolve().parents[1] / "sources" / f"{stem}.glyphs"
    if family in SOURCE_LOADERS:
        return stage_designspace(family, source, work / stem)
    return source


def main():
    args = family_parser(__doc__).parse_args()
    root = Path(__file__).resolve().parents[1]
    output_dir = root / "fonts" / "variable"
    output_dir.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=output_dir) as temporary_dir:
        work = Path(temporary_dir)
        staging = work / "fonts"
        staging.mkdir()
        for family in selected_families(args.family):
            otf_faces = []
            for stem, output_suffix in zip(source_stems(family), ("", "-Italic"), strict=True):
                source = prepare_variable_source(family, stem, work)
                for extension in FONTMAKE_FORMATS:
                    output = staging / f"{family}{output_suffix}-VariableFont{extension}"
                    build_variable_font(source, output, italic=bool(output_suffix))
                    if extension == ".otf":
                        otf_faces.append(output)
                    elif extension == ".ttf":
                        compress(output, output.with_suffix(".woff2"))

            build_otc(otf_faces, staging / f"{family}-VariableFont.otc")

        for output in staging.iterdir():
            format_dir = output_dir / output.suffix.removeprefix(".")
            format_dir.mkdir(exist_ok=True)
            output.replace(format_dir / output.name)
