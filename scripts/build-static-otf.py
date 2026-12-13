"""Build the static Scrupulous CFF OpenType fonts and collections."""

from build_families import family_parser, selected_families
from build_static import build_static_fonts


def main():
    args = family_parser(__doc__).parse_args()
    build_static_fonts("otf", selected_families(args.family))


if __name__ == "__main__":
    main()
