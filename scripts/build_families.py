"""Select which Scrupulous font families to build."""

import argparse


RELEASED_FAMILIES = {
    "screenplay": "Scrupulous-Screenplay",
    "screenplay-sans": "Scrupulous-Screenplay-Sans",
}
NOVEL_FAMILIES = {
    "novel": "Scrupulous-Novel",
    "novel-sans": "Scrupulous-Novel-Sans",
}
ACADEMIC_FAMILY = "Scrupulous-Academic"
ACADEMIC_SANS_FAMILY = "Scrupulous-Academic-Sans"
ACADEMIC_FAMILIES = {"academic": ACADEMIC_FAMILY, "academic-sans": ACADEMIC_SANS_FAMILY}
VARIABLE_SOURCE_FAMILIES = {**NOVEL_FAMILIES, **ACADEMIC_FAMILIES}
SOURCE_FAMILIES = {**RELEASED_FAMILIES, **VARIABLE_SOURCE_FAMILIES}


def family_parser(description, families=SOURCE_FAMILIES):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--family", choices=families,
        help="process a single family (default: screenplay and screenplay-sans)",
    )
    return parser


def selected_families(family):
    if family is None:
        return tuple(RELEASED_FAMILIES.values())
    return (SOURCE_FAMILIES[family],)


def source_stems(family):
    qualifier = " Variable" if family in VARIABLE_SOURCE_FAMILIES.values() else ""
    return tuple(f"{family}{suffix}{qualifier}" for suffix in ("", " Italic"))
