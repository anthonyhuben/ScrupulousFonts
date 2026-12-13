"""Build the exported static styles from the Scrupulous Glyphs sources."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.ttLib.woff2 import compress

from build_collection import build_otc
from build_families import source_stems


def build_static_fonts(font_format, families):
    root = Path(__file__).resolve().parents[1]
    fonts_dir = root / "fonts"
    output_dir = fonts_dir / font_format
    output_dir.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=output_dir) as temporary_dir:
        for family in families:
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

        staging = Path(temporary_dir)
        outputs = sorted(staging.glob(f"*.{font_format}"))
        if font_format == "otf":
            styles = ("Regular", "Italic", "Bold", "BoldItalic")
            for family in families:
                faces = [staging / f"{family}-{style}.otf" for style in styles]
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
