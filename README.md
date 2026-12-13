# ScrupulousFonts

Scrupulous-Screenplay and Scrupulous-Screenplay-Sans are monospaced screenplay fonts. Each family has Regular, Bold, Italic, and Bold Italic styles. The upright and italic variable fonts cover weights 400 to 700.

Scrupulous-Novel is a Glyphs 3 port of Libron’s four FontForge masters for long-form reading. Its separate upright and italic variable fonts cover weights 400 to 700. Novel includes Latin small caps (`smcp`, `c2sc`), oldstyle figures (`onum`), proportional figures (`pnum`), and contextual fractions (`frac`).

Scrupulous-Novel-Sans is Novel’s proportional sans companion for long-form reading. It draws on the letterforms of Scrupulous-Screenplay-Sans and carries over Novel’s weight range, character coverage, and OpenType features.

Scrupulous-Academic adapts Steve Matteson’s Tinos for academic writing. Its separate upright and italic variable fonts cover weights 400 to 700 and retain Tinos’s Latin, Cyrillic, Greek, and Hebrew coverage.

Scrupulous-Academic-Sans is the proportional sans companion to Scrupulous-Academic. It pairs Academic’s multilingual layout with open counters, a hooked lowercase `l`, a double-storey `g`, cursive italic forms, and slashed zeros.

| Family | Downloads or sources | Type specimen |
| --- | --- | --- |
| Scrupulous-Screenplay | [Fonts and design notes](docs/Scrupulous-Screenplay/README.md) | [SVG](Scrupulous-Screenplay-Specimen.svg) |
| Scrupulous-Screenplay-Sans | [Fonts and design notes](docs/Scrupulous-Screenplay-Sans/README.md) | [SVG](Scrupulous-Screenplay-Sans-Specimen.svg) |
| Scrupulous-Novel | [Fonts and design notes](docs/Scrupulous-Novel/README.md) | [SVG](Scrupulous-Novel-Specimen.svg) |
| Scrupulous-Novel-Sans | [Fonts and design notes](docs/Scrupulous-Novel-Sans/README.md) | [SVG](Scrupulous-Novel-Sans-Specimen.svg) |
| Scrupulous-Academic | [Fonts and design notes](docs/Scrupulous-Academic/README.md) | [SVG](Scrupulous-Academic-Specimen.svg) |
| Scrupulous-Academic-Sans | [Fonts and design notes](docs/Scrupulous-Academic-Sans/README.md) | [SVG](Scrupulous-Academic-Sans-Specimen.svg) |

The families are distributed under the SIL Open Font License 1.1. [License and copyright notices](OFL.txt)

## Download the fonts

[Download all six families](https://github.com/anthonyhuben/ScrupulousFonts/releases/latest/download/ScrupulousFonts.zip) or pick an individual family on the [latest release page](https://github.com/anthonyhuben/ScrupulousFonts/releases/latest). Each family ZIP includes static and variable OTF, TTF, WOFF2, and OpenType collections, plus editable Glyphs, UFO, and Designspace sources and the SIL Open Font License.

## Build the fonts

The build commands write variable fonts to `fonts/variable/`, static fonts to the matching format folders under `fonts/`, and UFO masters and Designspace files to `fonts/ufo/`.

From this directory, set up the shared build environment with Python 3.11 or later.

```sh
python3 -m venv venv
. venv/bin/activate
python -m pip install -r requirements.txt
```

| Command | Output |
| --- | --- |
| `python scripts/build-variable.py` | OpenType, TrueType, WOFF2, and OpenType collections in `fonts/variable/` |
| `python scripts/build-static-otf.py` | Static OpenType fonts in `fonts/otf/` and collections in `fonts/otc/` |
| `python scripts/build-static-ttf.py` | Unhinted TrueType fonts in `fonts/ttf/` and WOFF2 fonts in `fonts/woff2/` |
| `python scripts/build-ufo.py` | UFO 3 masters and Designspace files in `fonts/ufo/` |

Each command builds Scrupulous-Screenplay and Scrupulous-Screenplay-Sans by default. Pass `--family screenplay`, `--family screenplay-sans`, `--family novel`, `--family novel-sans`, `--family academic`, or `--family academic-sans` to build a single family.

Edit the Glyphs sources in [sources/](sources/). Each Designspace file opens alongside its corresponding UFO masters. Each Novel, Novel Sans, Academic, and Academic Sans Designspace contains the two weight masters for one variable face.

## Export the specimens

With librsvg available, run `python scripts/export-specimen-png.py` to regenerate the Screenplay and Screenplay Sans specimen PNGs. Pass `--family screenplay` or `--family screenplay-sans` to select one specimen. Use `--width` to resize the export and `--output` with a single family to choose a destination.
