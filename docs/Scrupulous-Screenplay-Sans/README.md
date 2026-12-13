# Scrupulous-Screenplay-Sans

Scrupulous-Screenplay-Sans is a monospaced sans serif family for screenplays. It adapts the Courier Prime Sans outlines designed by Alan Dague-Greene for John August and originally released as Highland Sans by Quote-Unquote Apps. The four styles pair open counters and cursive italics with a heavier Regular weight, a hooked lowercase `l`, and a slashed zero.

See the screenplay sample, four styles, and full character set in the type specimen. [SVG](../../Scrupulous-Screenplay-Sans-Specimen.svg)

Scrupulous-Screenplay-Sans is distributed under the SIL Open Font License (OFL) version 1.1. [License and copyright notices](../../OFL.txt)

## Fonts

All variable fonts support continuous weights from 400 (Regular) to 700 (Bold).

- Variable WOFF2 ([upright](../../fonts/variable/woff2/Scrupulous-Screenplay-Sans-VariableFont.woff2), [italic](../../fonts/variable/woff2/Scrupulous-Screenplay-Sans-Italic-VariableFont.woff2))
- Variable OpenType (CFF2) ([upright](../../fonts/variable/otf/Scrupulous-Screenplay-Sans-VariableFont.otf), [italic](../../fonts/variable/otf/Scrupulous-Screenplay-Sans-Italic-VariableFont.otf))
- [Variable OpenType Collection (CFF2)](../../fonts/variable/otc/Scrupulous-Screenplay-Sans-VariableFont.otc) bundles the upright and italic faces.
- Variable TrueType ([upright](../../fonts/variable/ttf/Scrupulous-Screenplay-Sans-VariableFont.ttf), [italic](../../fonts/variable/ttf/Scrupulous-Screenplay-Sans-Italic-VariableFont.ttf))

To generate static OpenType, TrueType, and WOFF2 files, run the static build scripts with `--family screenplay-sans`. [Shared build instructions](../../README.md#build-the-fonts)

At 12 pt, each character cell is about 7.2 pt wide. Lowercase `i` and `l` use short entry strokes and rounded terminals inspired by Courier Prime Sans. The upright `i` has a broad foot, and the italic `i` shares the hooked exit of `l`. The capital `I`, lowercase `l`, and digit `1` have distinct silhouettes. The lowercase `g` keeps the Scrupulous-Screenplay double-storey form, with strokes matched to the Screenplay Sans family. The hyphen and en dash have different lengths within the same advance width. Typed pairs such as `fi` and `fl` and Catalan sequences such as `l·l` keep their individual cells. Combining accents share the preceding letter’s cell.

Enable OpenType Fractions (`frac`) to typeset standalone `1/8` through `7/8` as single glyphs for screenplay breakdowns. For one cell per typed character, leave `frac` off. You can also type `⅛`, `⅜`, `⅝`, and `⅞` directly. The eighth glyphs are adapted from [Kyle Morck’s Courier Prime patch](https://github.com/bantamhq/CourierPrime/commit/d6dfacc4e6dcf3e2026f575c0ca7ac15ef955708).

Both faces include UI symbols for Scrupulous Studio. The set includes directional arrows (`← ↑ → ↓ ↔ ↕ ↖ ↗ ↘ ↙`), keyboard shortcuts (`⇧ ⌃ ⌘ ⌥ ⌫`), playback controls (`⏮ ⏭ ⏵ ⏸ ⏹`), and list and status marks (`▪ ☐ ☑ ✓ ✕`). Each symbol occupies one character cell.

## Use the variable web fonts

Place both variable WOFF2 files next to your stylesheet and include these rules. Set `font-family: "Scrupulous-Screenplay-Sans", monospace` on the text you want to render. [CSS Fonts specification](https://www.w3.org/TR/css-fonts-4/#font-face-rule)

```css
@font-face {
  font-family: "Scrupulous-Screenplay-Sans";
  src: url("Scrupulous-Screenplay-Sans-VariableFont.woff2") format("woff2");
  font-style: normal;
  font-weight: 400 700;
  font-display: swap;
}

@font-face {
  font-family: "Scrupulous-Screenplay-Sans";
  src: url("Scrupulous-Screenplay-Sans-Italic-VariableFont.woff2") format("woff2");
  font-style: italic;
  font-weight: 400 700;
  font-display: swap;
}
```

## Editable sources

Edit the [upright](../../sources/Scrupulous-Screenplay-Sans.glyphs) and [italic](../../sources/Scrupulous-Screenplay-Sans%20Italic.glyphs) Glyphs sources. Run `python scripts/build-ufo.py --family screenplay-sans` to export their Designspaces and UFO masters. [Shared build instructions](../../README.md#build-the-fonts)

## Upstream references

- [Courier Prime Sans source project](https://github.com/quoteunquoteapps/CourierPrimeSans)
- [Courier Prime source project](https://github.com/quoteunquoteapps/CourierPrime)
- [SIL Open Font License](http://scripts.sil.org/OFL)
