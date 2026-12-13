# Scrupulous-Academic-Sans

Scrupulous-Academic-Sans is the proportional sans companion to Scrupulous-Academic. It keeps Academic’s line metrics and raises the x-height for reading at text sizes. Its 3,011 encoded characters cover Latin, Greek, Cyrillic, and Hebrew. [Type specimen](../../Scrupulous-Academic-Sans-Specimen.svg)

The hooked `l`, double-storey `g`, and slashed zero follow Screenplay Sans and Novel Sans. The capital `I` is a straight stem at cap height, with narrower spacing to suit the simpler shape. The hooked `l` and the flagged digit `1` remain easy to distinguish. The italic keeps the Academic slant and takes its single-storey `a` and descending `f` from Novel Sans.

The Latin, Greek, and Cyrillic sans outlines adapt Steve Matteson’s Arimo to Academic’s proportions. Letters such as `s` and `S` have wider advances where the original serif spacing would thin the sans strokes. Hebrew letters and pointed Hebrew shaping come from Academic. The figures are tabular, with slashed zeros in the lining, superscript, and subscript sets. [Arimo project](https://github.com/googlefonts/Arimo) · [License and copyright notices](../../OFL.txt)

The upright and italic masters balance cap stems, the bowls of `g`, and the thin strokes in Hebrew. Dots and rule strokes gain weight together across punctuation and common math operators. Superscript and subscript figures and operators follow the weight of their full-size forms and sit on shared baselines. The italic `a` has more room to its right, and the descending `f` has extra clearance in tight pairs.

## Fonts

The upright and italic faces each have a continuous `wght` axis from 400 to 700.

| Format | Upright | Italic |
| --- | --- | --- |
| Variable WOFF2 | [Upright](../../fonts/variable/woff2/Scrupulous-Academic-Sans-VariableFont.woff2) | [Italic](../../fonts/variable/woff2/Scrupulous-Academic-Sans-Italic-VariableFont.woff2) |
| Variable OpenType (CFF2) | [Upright](../../fonts/variable/otf/Scrupulous-Academic-Sans-VariableFont.otf) | [Italic](../../fonts/variable/otf/Scrupulous-Academic-Sans-Italic-VariableFont.otf) |
| Variable TrueType | [Upright](../../fonts/variable/ttf/Scrupulous-Academic-Sans-VariableFont.ttf) | [Italic](../../fonts/variable/ttf/Scrupulous-Academic-Sans-Italic-VariableFont.ttf) |

The [variable OpenType collection](../../fonts/variable/otc/Scrupulous-Academic-Sans-VariableFont.otc) bundles both faces.

## Sources and builds

Edit the [upright](../../sources/Scrupulous-Academic-Sans%20Variable.glyphs) and [italic](../../sources/Scrupulous-Academic-Sans%20Italic%20Variable.glyphs) Glyphs 3 sources. The matching [upright](../../sources/Scrupulous-Academic-Sans%20Variable.fea) and [italic](../../sources/Scrupulous-Academic-Sans%20Italic%20Variable.fea) feature files hold Academic’s weight-dependent Hebrew mark placement.

Use the shared Python environment to build the fonts and export editable UFO masters. [Shared build instructions](../../README.md#build-the-fonts)

```sh
python scripts/build-variable.py --family academic-sans
python scripts/build-ufo.py --family academic-sans
```

The [source preparation script](../../scripts/prepare_academic_sans_sources.py) records the original outline adaptation. To regenerate the Glyphs and feature sources, pass it the paths to the OFL Arimo 1.341 upright and italic variable TTFs, in that order. Regeneration overwrites edits to those sources. [Google Fonts Arimo distribution](https://github.com/google/fonts/tree/main/ofl/arimo)
