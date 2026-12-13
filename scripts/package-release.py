#!/usr/bin/env python3
"""Build and validate a release ZIP for one Scrupulous family."""

import argparse
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.ttLib import TTCollection, TTFont

from build_families import SOURCE_FAMILIES, source_stems
from build_static import STATIC_STYLES, build_static_fonts


ROOT = Path(__file__).resolve().parents[1]
FORMATS = ("otf", "ttf", "woff2", "otc")


def check_font(path, variable):
    collection = path.suffix == ".otc"
    opener = TTCollection if collection else TTFont
    with opener(path) as compiled:
        faces = compiled.fonts if collection else [compiled]
        expected_count = (2 if variable else 4) if collection else 1
        if len(faces) != expected_count:
            raise ValueError(f"{path.name} has {len(faces)} faces, expected {expected_count}")
        names = [face["name"].getDebugName(6) for face in faces]
        if not all(names) or len(set(names)) != expected_count:
            raise ValueError(f"{path.name} has duplicate or missing PostScript names")

        for face in faces:
            outlines = (
                ("CFF2" if variable else "CFF ")
                if path.suffix in (".otf", ".otc")
                else "glyf"
            )
            expected_flavor = "woff2" if path.suffix == ".woff2" else None
            if outlines not in face or face.flavor != expected_flavor or not face.getBestCmap():
                raise ValueError(f"{path.name} has unexpected outlines, encoding, or format")
            if variable:
                axes = [(axis.axisTag, axis.minValue, axis.maxValue) for axis in face["fvar"].axes]
                if axes != [("wght", 400, 700)]:
                    raise ValueError(f"{path.name} has unexpected variation axes")
            elif "fvar" in face:
                raise ValueError(f"{path.name} still has variation axes")


def add_fonts(archive, family, variable):
    kind = "variable" if variable else "static"
    directory = ROOT / "fonts"
    if variable:
        directory /= kind
        stems = (f"{family}-VariableFont", f"{family}-Italic-VariableFont")
    else:
        stems = tuple(f"{family}-{style}" for style in STATIC_STYLES)

    for font_format in FORMATS:
        names = stems
        if font_format == "otc":
            names = (f"{family}-VariableFont" if variable else family,)
        for name in names:
            path = directory / font_format / f"{name}.{font_format}"
            check_font(path, variable)
            archive.write(path, f"{family}/{kind}/{font_format}/{path.name}")


def add_sources(archive, family):
    ufo_dir = ROOT / "fonts" / "ufo"
    packaged_ufos = set()
    for stem in source_stems(family):
        for extension in ("glyphs", "fea"):
            path = ROOT / "sources" / f"{stem}.{extension}"
            if extension == "glyphs" or path.is_file():
                archive.write(path, f"{family}/sources/glyphs/{path.name}")

        designspace = ufo_dir / f"{stem}.designspace"
        archive.write(designspace, f"{family}/sources/ufo/{designspace.name}")
        masters = DesignSpaceDocument.fromfile(designspace).sources
        if len({master.path for master in masters if master.layerName is None}) < 2:
            raise ValueError(f"{designspace.name} must reference at least two full UFO masters")
        for master in masters:
            ufo = Path(master.path)
            if ufo in packaged_ufos:
                continue
            if not (ufo / "metainfo.plist").is_file():
                raise ValueError(f"{designspace.name} is missing master {ufo.name}")
            packaged_ufos.add(ufo)
            for path in sorted(ufo.rglob("*")):
                if path.is_file():
                    archive.write(path, f"{family}/sources/ufo/{path.relative_to(ufo_dir).as_posix()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", choices=SOURCE_FAMILIES, required=True)
    args = parser.parse_args()
    family = SOURCE_FAMILIES[args.family]

    for script in ("build-variable.py", "build-ufo.py"):
        subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--family", args.family], check=True)
    for extension in ("otf", "ttf"):
        build_static_fonts(extension, (family,), variable_dir=ROOT / "fonts" / "variable")

    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    destination = dist / f"{family}.zip"
    temporary = destination.with_suffix(".zip.tmp")
    try:
        with ZipFile(temporary, "w", compression=ZIP_DEFLATED) as archive:
            add_fonts(archive, family, variable=False)
            add_fonts(archive, family, variable=True)
            add_sources(archive, family)
            for name in ("OFL.txt", "AUTHORS.txt"):
                archive.write(ROOT / name, f"{family}/{name}")
            specimen = ROOT / f"{family}-Specimen.svg"
            if specimen.is_file():
                archive.write(specimen, f"{family}/{specimen.name}")
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Created {destination}")


if __name__ == "__main__":
    main()
