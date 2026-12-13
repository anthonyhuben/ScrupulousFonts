# Scrupulous-Academic

Scrupulous-Academic is a serif family based on Tinos, designed by Steve Matteson. It retains the reference advances and covers Latin, Cyrillic, Greek, and Hebrew. The family is distributed under the SIL Open Font License version 1.1. [License and copyright notices](../../OFL.txt) · [Tinos project](https://github.com/googlefonts/tinos) · [Type specimen](../../Scrupulous-Academic-Specimen.svg)

## Fonts

The upright and italic variable fonts each have a continuous `wght` axis from 400 to 700. The upright endpoints are Regular and Bold. The italic endpoints are Italic and Bold Italic. The default zero has a rising slash, as do the superscript and subscript zeros.

| Format | Upright | Italic |
| --- | --- | --- |
| Variable WOFF2 | [Upright](../../fonts/variable/woff2/Scrupulous-Academic-VariableFont.woff2) | [Italic](../../fonts/variable/woff2/Scrupulous-Academic-Italic-VariableFont.woff2) |
| Variable OpenType (CFF2) | [Upright](../../fonts/variable/otf/Scrupulous-Academic-VariableFont.otf) | [Italic](../../fonts/variable/otf/Scrupulous-Academic-Italic-VariableFont.otf) |
| Variable TrueType | [Upright](../../fonts/variable/ttf/Scrupulous-Academic-VariableFont.ttf) | [Italic](../../fonts/variable/ttf/Scrupulous-Academic-Italic-VariableFont.ttf) |

The [variable OpenType collection](../../fonts/variable/otc/Scrupulous-Academic-VariableFont.otc) bundles both faces.

## Use the variable web fonts

Place both variable WOFF2 files next to your stylesheet.

```css
@font-face {
  font-family: "Scrupulous-Academic";
  src: url("Scrupulous-Academic-VariableFont.woff2") format("woff2");
  font-style: normal;
  font-weight: 400 700;
  font-display: swap;
}

@font-face {
  font-family: "Scrupulous-Academic";
  src: url("Scrupulous-Academic-Italic-VariableFont.woff2") format("woff2");
  font-style: italic;
  font-weight: 400 700;
  font-display: swap;
}

.paper {
  font-family: "Scrupulous-Academic", serif;
  font-weight: 450;
}
```

## Sources and builds

Edit outlines, advances, anchors, and kerning in the [upright](../../sources/Scrupulous-Academic%20Variable.glyphs) and [italic](../../sources/Scrupulous-Academic%20Italic%20Variable.glyphs) Glyphs 3 sources. Each file contains two weight masters.

Four Hebrew mark-to-base lookups and three contextual accent-positioning lookups have weight-dependent values. The build interpolates the per-glyph values in the matching feature files. Glyphs previews those lookups at their 400 coordinates. The other feature definitions and master kerning are in the Glyphs sources. [Upright positioning](../../sources/Scrupulous-Academic%20Variable.fea) · [Italic positioning](../../sources/Scrupulous-Academic%20Italic%20Variable.fea)

The upright Regular reference uses contextual mark positioning. Its Bold reference also uses anchor-driven mark attachment. The variable build enables that extra attachment pass at upright weights 401–700. The italic face uses both forms of mark positioning across its range.

From the project root, run the following commands in the shared Python environment. [Shared build instructions](../../README.md#build-the-fonts)

```sh
python scripts/build-variable.py --family academic
python scripts/build-ufo.py --family academic
```

Open the `Scrupulous-Academic Variable.designspace` and `Scrupulous-Academic Italic Variable.designspace` exports with their respective UFO masters in `fonts/ufo/`.

## Master conversion

The conversion used the four original single-style Glyphs masters as its inputs. It reorders contours and components, uses exact cubic equivalents for quadratic Béziers, and subdivides curves at matched points. It retains compatible components and expands constructs whose component structures differ by weight. Where component editing affects anchor inheritance, the original inherited positions are recorded explicitly. Missing anchors use the corresponding component anchor when available, or the other master’s position adjusted for the change in advance.

The peseta, Cyrillic `uniA65D`, italic `uni02A6`, and barred T use coincident connecting lines where a gap closes or opens between masters. The conversion joins overlapping parts of selected ring, cedilla, ogonek, and stroked designs. Small counters that close with weight collapse into a point at the appropriate endpoint.

Four deliberate corrections preserve the designs through interpolation. Upright Regular’s low acute accent (U+02CF) rises, and upright Bold’s small chi with low right ring (U+AB54) has an open ring counter. Italic `uni03C5030403130301` uses smooth breathing, and italic U+1FAD uses rough breathing. Together, those two Greek corrections align the light master with the breathing marked by each character and already present at Bold Italic.

Academic’s slashed zero takes its direction from Scrupulous-Novel. The slash splits the existing counter, preserves the outer contour and advance, and thickens between the two weight masters.

The migration script records the original contour decisions. To repeat the conversion from archived copies of the original Glyphs files, run `python scripts/prepare_academic_sources.py /path/to/reference-directory`. This overwrites edits to the two variable Glyphs sources and their feature files.

## Verification

Both faces retain all 3,011 encoded characters. The upright face has 3,285 glyphs and the italic face has 3,290, including unencoded glyphs used in layout. All endpoint advances and original anchor coordinates match their references, and all four UFOs retain their original kerning pairs and values.

Compared with TrueType builds of the four reference sources, the maximum change to any outline bounds coordinate is 0.081 font units outside the four deliberate corrections, on a 2,048-unit em. The corrected light italic Greek outlines change their bounds by 1 unit for `uni03C5030403130301` and 37 units for U+1FAD. The upright acute and chi corrections preserve their outline bounds.

The exported masters pass the fontTools interpolation diagnostics. TrueType and CFF2 outlines were drawn at weights 400, 475, 550, 625, and 700. HarfBuzz endpoint comparisons matched the sampled Hebrew, Latin, and Cyrillic shaping. The sampled Greek shaping matched except for the light italic sequence iota with diaeresis, breve, and acute, where the newly matched anchor attaches the breve at 400.
