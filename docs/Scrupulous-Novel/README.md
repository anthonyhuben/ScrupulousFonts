# Scrupulous-Novel

Scrupulous-Novel adapts Libron’s four FontForge masters for long-form reading. It includes Latin small caps (`smcp`, `c2sc`), oldstyle figures (`onum`), proportional figures (`pnum`), and contextual fractions (`frac`). Zero is slashed across the figure sets in both the upright and italic faces. [Libron sources](https://github.com/nicoverbruggen/libron/tree/main/src)

Scrupulous-Novel is distributed under the SIL Open Font License version 1.1. [License and copyright notices](../../OFL.txt)

See the reading sample, weight range, OpenType examples, and complete character set in the type specimen. [SVG](../../Scrupulous-Novel-Specimen.svg)

## Fonts

The upright and italic variable fonts each have a continuous `wght` axis from 400 (Regular or Italic) to 700 (Bold or Bold Italic). Choose the upright or italic face by style.

| Format | Upright | Italic |
| --- | --- | --- |
| Variable WOFF2 | [Upright](../../fonts/variable/woff2/Scrupulous-Novel-VariableFont.woff2) | [Italic](../../fonts/variable/woff2/Scrupulous-Novel-Italic-VariableFont.woff2) |
| Variable OpenType (CFF2) | [Upright](../../fonts/variable/otf/Scrupulous-Novel-VariableFont.otf) | [Italic](../../fonts/variable/otf/Scrupulous-Novel-Italic-VariableFont.otf) |
| Variable TrueType | [Upright](../../fonts/variable/ttf/Scrupulous-Novel-VariableFont.ttf) | [Italic](../../fonts/variable/ttf/Scrupulous-Novel-Italic-VariableFont.ttf) |

The [variable OpenType collection](../../fonts/variable/otc/Scrupulous-Novel-VariableFont.otc) bundles both faces.

## Use the variable web fonts

Place both variable WOFF2 files next to your stylesheet.

```css
@font-face {
  font-family: "Scrupulous-Novel";
  src: url("Scrupulous-Novel-VariableFont.woff2") format("woff2");
  font-style: normal;
  font-weight: 400 700;
  font-display: swap;
}

@font-face {
  font-family: "Scrupulous-Novel";
  src: url("Scrupulous-Novel-Italic-VariableFont.woff2") format("woff2");
  font-style: italic;
  font-weight: 400 700;
  font-display: swap;
}

.manuscript {
  font-family: "Scrupulous-Novel", serif;
  font-weight: 450;
}
```

## Sources and builds

Use the [upright](../../sources/Scrupulous-Novel%20Variable.glyphs) and [italic](../../sources/Scrupulous-Novel%20Italic%20Variable.glyphs) Glyphs 3 files to edit outlines, anchors, and metrics. Each contains two masters. Edit weight-dependent kerning and mark attachment in the matching [upright](../../sources/Scrupulous-Novel%20Variable.fea) and [italic](../../sources/Scrupulous-Novel%20Italic%20Variable.fea) OpenType feature files.

Run `python scripts/build-variable.py --family novel` from the project root to build the fonts, or `python scripts/build-ufo.py --family novel` to export both Designspaces and their UFO masters. [Shared build instructions](../../README.md#build-the-fonts)

The variable masters retain the source advances and line metrics. Their compatible outlines use reordered contours, subdivided Bézier curves, and decomposed components where structures differ. At the weight endpoints, compiled outline bounds are within 2 units on a 2,000-unit em of the original designs. Changes in the counters of the won and guaraní signs use collapsed contours, and the horizontal bar of the plus–minus sign meets the vertical stem at Bold. The unencoded `T_h` glyph occurs only in the original Regular source. The upright variable face carries its Regular design through the weight range.
