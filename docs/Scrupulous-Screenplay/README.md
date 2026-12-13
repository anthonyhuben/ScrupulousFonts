# Scrupulous-Screenplay

Scrupulous-Screenplay is a derivative of Courier Prime, the monospaced screenplay font designed by Alan Dague-Greene for John August and released by Quote-Unquote Apps. Its stroke weights are tuned using measurements from the Courier Final Draft samples.

Scrupulous-Screenplay is distributed under the SIL Open Font License (OFL) version 1.1. The expanded repertoire adapts outlines from Scrupulous-Academic and Vietnamese accent forms from Scrupulous-Novel. [License and source credits](../../OFL.txt)

Version 3.033 covers 1,786 encoded characters in both faces, including extended Latin for languages such as Vietnamese and Yoruba, IPA, modern and polytonic Greek, extended Cyrillic, and Hebrew with vowel points. Letters use the same 1,228-unit character cell, while combining marks attach without an advance.

The Greek letters use fuller lowercase shapes and the rounded slab serifs of the Latin designs. Accented forms share those letter shapes, with extra clearance where breathings and accents sit beside a capital.

Cyrillic stems, crossbars, and serifs follow the same rounded slab design as the Latin letters. Ш and Щ gain more weight toward Bold, and Ukrainian ї uses a dotless stem beneath its two dots. The Serbian and Macedonian italic forms retain their local letter shapes.

The copyright, registered, and sound recording signs share a ring around Screenplay letterforms. Punctuation dots and diacritics follow the weight axis, and the percent and per mille signs fit their character cells. All ten digits are available as superscripts and subscripts.

See the screenplay sample, four styles, and multilingual samples in the [type specimen](../../Scrupulous-Screenplay-Specimen.svg).

## Fonts

All variable fonts support continuous weights from 400 (Regular) to 700 (Bold).

- Variable WOFF2 ([upright](../../fonts/variable/woff2/Scrupulous-Screenplay-VariableFont.woff2), [italic](../../fonts/variable/woff2/Scrupulous-Screenplay-Italic-VariableFont.woff2))
- Variable OpenType (CFF2) ([upright](../../fonts/variable/otf/Scrupulous-Screenplay-VariableFont.otf), [italic](../../fonts/variable/otf/Scrupulous-Screenplay-Italic-VariableFont.otf))
- [Variable OpenType Collection (CFF2)](../../fonts/variable/otc/Scrupulous-Screenplay-VariableFont.otc) bundles the upright and italic faces.
- Variable TrueType ([upright](../../fonts/variable/ttf/Scrupulous-Screenplay-VariableFont.ttf), [italic](../../fonts/variable/ttf/Scrupulous-Screenplay-Italic-VariableFont.ttf))

To generate static OpenType, TrueType, and WOFF2 files, run the static build scripts with `--family screenplay`. [Shared build instructions](../../README.md#build-the-fonts)

At 12 pt, each character cell is about 7.2 pt wide. The digit `0` uses a slash adapted from Courier Prime Code and matched to each Scrupulous-Screenplay weight. The hyphen and en dash share an outline. Italic letter pairs such as `fi` and `fl` and Catalan sequences such as `l·l` keep their individual cells. Combining accents share the preceding letter’s cell.

Enable OpenType Fractions (`frac`) to typeset standalone `1/8` through `7/8` as single glyphs for screenplay breakdowns. For one cell per typed character, leave `frac` off. You can also type `⅛`, `⅜`, `⅝`, and `⅞` directly. The eighth glyphs are adapted from [Kyle Morck’s Courier Prime patch](https://github.com/bantamhq/CourierPrime/commit/d6dfacc4e6dcf3e2026f575c0ca7ac15ef955708).

## Use the variable web fonts

Place both variable WOFF2 files next to your stylesheet and include these rules. Set `font-family: "Scrupulous-Screenplay", monospace` on the text you want to render. [CSS Fonts specification](https://www.w3.org/TR/css-fonts-4/#font-face-rule)

```css
@font-face {
  font-family: "Scrupulous-Screenplay";
  src: url("Scrupulous-Screenplay-VariableFont.woff2") format("woff2");
  font-style: normal;
  font-weight: 400 700;
  font-display: swap;
}

@font-face {
  font-family: "Scrupulous-Screenplay";
  src: url("Scrupulous-Screenplay-Italic-VariableFont.woff2") format("woff2");
  font-style: italic;
  font-weight: 400 700;
  font-display: swap;
}
```

## Editable sources

Edit the [upright](../../sources/Scrupulous-Screenplay.glyphs) and [italic](../../sources/Scrupulous-Screenplay%20Italic.glyphs) Glyphs sources. Run `python scripts/build-ufo.py --family screenplay` to export their Designspaces and UFO masters. [Shared build instructions](../../README.md#build-the-fonts)

## Upstream references

- [Courier Prime official site](http://quoteunquoteapps.com/courierprime/)
- [Courier Prime source project](https://github.com/quoteunquoteapps/CourierPrime)
- [Introducing Courier Prime](http://johnaugust.com/2013/introducing-courier-prime) by John August
- [SIL Open Font License](http://scripts.sil.org/OFL)
