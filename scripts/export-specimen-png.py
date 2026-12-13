#!/usr/bin/env python3
"""Export the Scrupulous specimen SVGs as PNGs using librsvg."""

import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from build_families import RELEASED_FAMILIES, family_parser, selected_families


def main():
    parser = family_parser(__doc__, RELEASED_FAMILIES)
    parser.add_argument(
        "-o", "--output", type=Path,
        help="destination for a single family (default: beside its SVG)",
    )
    parser.add_argument(
        "--width", type=int, metavar="PIXELS",
        help="output width in pixels, preserving the aspect ratio (default: SVG width)",
    )
    args = parser.parse_args()

    if args.width is not None and args.width < 1:
        parser.error("--width must be at least 1 pixel")

    root = Path(__file__).resolve().parents[1]
    sources = {family: root / f"{family}-Specimen.svg" for family in RELEASED_FAMILIES.values()}
    output = None
    if args.output is not None:
        if args.family is None:
            parser.error("--output requires --family")
        output = args.output.expanduser().absolute()
        if output.resolve() in {source.resolve() for source in sources.values()}:
            parser.error("--output must be different from either specimen SVG")

    converter = shutil.which("rsvg-convert")
    if converter is None:
        raise SystemExit("rsvg-convert is required. Install librsvg and add it to your PATH.")

    command = [converter, "--format", "png"]
    if args.width is not None:
        command.extend(["--width", str(args.width), "--keep-aspect-ratio"])

    for family in selected_families(args.family):
        source = sources[family]
        export_png(command, source, output if output is not None else source.with_suffix(".png"))


def export_png(command, source, output):
    try:
        # Publish the PNG only after rendering succeeds.
        with TemporaryDirectory(dir=output.parent) as temporary_dir:
            staged = Path(temporary_dir) / source.with_suffix(".png").name
            subprocess.run([*command, "--output", staged, source], check=True)
            staged.replace(output)
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"rsvg-convert failed with exit code {error.returncode}.") from None
    except OSError as error:
        raise SystemExit(f"Could not export the PNG. {error}") from None

    print(output)


if __name__ == "__main__":
    main()
