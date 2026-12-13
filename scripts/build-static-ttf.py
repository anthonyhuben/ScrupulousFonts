"""Build the static Scrupulous TrueType and WOFF2 fonts."""

from build_families import RELEASED_FAMILIES, family_parser, selected_families
from build_static import build_static_fonts


def main():
    args = family_parser(__doc__, RELEASED_FAMILIES).parse_args()
    build_static_fonts("ttf", selected_families(args.family))


if __name__ == "__main__":
    main()
