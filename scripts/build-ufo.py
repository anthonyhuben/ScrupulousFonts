"""Export the editable UFO masters and Designspace files from Glyphs."""

from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from fontTools.designspaceLib import DesignSpaceDocument
from glyphsLib import build_masters

from build_families import family_parser, selected_families, source_stems
from build_sources import ACADEMIC_UPRIGHT_STEMS, condition_academic_marks, load_source


def main():
    args = family_parser(__doc__).parse_args()
    root = Path(__file__).resolve().parents[1]
    output_dir = root / "fonts" / "ufo"
    output_dir.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=output_dir.parent) as temporary_dir:
        staging = Path(temporary_dir) / "masters"
        staging.mkdir()
        inputs = (
            (family, stem)
            for family in selected_families(args.family)
            for stem in source_stems(family)
        )
        for family, source_stem in inputs:
            source = root / "sources" / f"{source_stem}.glyphs"
            font = load_source(family, source)
            for master in font.masters:
                # Preserve the existing UFO package names for editors and scripts.
                suffix = "" if master.name == "Regular" else f" {master.name}"
                master.customParameters["UFO Filename"] = f"{font.familyName}{suffix}.ufo"

            masters = build_masters(
                font,
                staging,
                designspace_path=staging / f"{source_stem}.designspace",
                designspace_instance_dir=staging / "instances",
                write_skipexportglyphs=True,
            )
            if source_stem in ACADEMIC_UPRIGHT_STEMS:
                designspace = DesignSpaceDocument.fromfile(masters.designspace_path)
                for descriptor in designspace.sources:
                    descriptor.font = masters.ufos[descriptor.filename]
                condition_academic_marks(designspace)
                for descriptor in designspace.sources:
                    path = Path(descriptor.path) / "features.fea"
                    path.write_text(descriptor.font.features.text, encoding="utf-8")

        # Replace complete packages so glyphs removed from the sources are also
        # removed from the export. Restore the previous set if publishing fails.
        previous = Path(temporary_dir) / "previous"
        previous.mkdir()
        with ExitStack() as rollback:
            for export in sorted(staging.iterdir()):
                destination = output_dir / export.name
                if destination.exists():
                    backup = previous / export.name
                    destination.replace(backup)
                    rollback.callback(backup.replace, destination)
                export.replace(destination)
                rollback.callback(destination.replace, export)
            rollback.pop_all()


if __name__ == "__main__":
    main()
