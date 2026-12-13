# Scrupulous-Novel-Sans

Scrupulous-Novel-Sans is the proportional sans companion to Scrupulous-Novel. It adapts Scrupulous-Screenplay-Sans’s open counters, hooked lowercase `l`, double-storey `g`, and slashed zero to Novel’s reading proportions. Its upright and cursive italic faces include Latin small caps (`smcp`, `c2sc`), oldstyle figures (`onum`), proportional figures (`pnum`), and contextual fractions (`frac`).

Stem weights, sidebearings, and kerning are tuned for the sans outlines across both masters.

The family is distributed under the SIL Open Font License version 1.1. [License and copyright notices](../../OFL.txt)

The specimen shows upright and italic reading samples, four weights, OpenType features, and all 787 encoded characters. [SVG](../../Scrupulous-Novel-Sans-Specimen.svg)

## Fonts

The upright and italic variable fonts each cover weights 400 to 700.

[Download Scrupulous-Novel-Sans](https://github.com/anthonyhuben/ScrupulousFonts/releases/latest/download/Scrupulous-Novel-Sans.zip) for static and variable OTF, TTF, WOFF2, and OpenType collections, plus editable sources. The variable collection contains the upright and italic faces.

## Sources and builds

Edit the outlines, anchors, and metrics in the [upright](../../sources/Scrupulous-Novel-Sans%20Variable.glyphs) and [italic](../../sources/Scrupulous-Novel-Sans%20Italic%20Variable.glyphs) Glyphs 3 sources. The companion [upright](../../sources/Scrupulous-Novel-Sans%20Variable.fea) and [italic](../../sources/Scrupulous-Novel-Sans%20Italic%20Variable.fea) feature files contain weight-dependent kerning and mark placement.

Run `python scripts/build-variable.py --family novel-sans` to build the fonts or `python scripts/build-ufo.py --family novel-sans` to export both Designspaces and their UFO masters. [Shared build instructions](../../README.md#build-the-fonts)
