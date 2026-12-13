"""Load font sources with their family-specific layout data."""

from fontTools.feaLib import ast
from glyphsLib import GSFont
from ufo2ft.featureCompiler import VariableFeatureCompiler, parseLayoutFeatures
from ufo2ft.featureWriters import MarkFeatureWriter

from build_families import ACADEMIC_FAMILIES, NOVEL_FAMILIES
from build_novel_variable import load_novel_source


ACADEMIC_MARK_LOOKUPS = ("MarkToBase53", "MarkToBase55", "MarkToBase57", "MarkToBase59")
ACADEMIC_ACCENT_LOOKUPS = ("SinglePositioning61", "SinglePositioning62", "PairPositioning63")
ACADEMIC_UPRIGHT_STEMS = {f"{family} Variable" for family in ACADEMIC_FAMILIES.values()}


def load_academic_source(source):
    font = GSFont(source)
    lookups = ACADEMIC_MARK_LOOKUPS + ACADEMIC_ACCENT_LOOKUPS
    prefixes = [prefix for prefix in font.featurePrefixes if prefix.name in lookups]
    if tuple(prefix.name for prefix in prefixes) != lookups:
        raise ValueError(f"{source.name} is missing the expected Hebrew lookups")
    prefixes[0].code = source.with_suffix(".fea").read_text(encoding="utf-8")
    for prefix in prefixes[1:]:
        prefix.code = ""
    return font


def condition_academic_marks(designspace):
    """Keep the upright Regular reference's contextual-only mark feature."""
    designspace.findDefault()
    default_font = designspace.default.font
    features = parseLayoutFeatures(default_font)
    manual = next(
        block for block in features.statements
        if isinstance(block, ast.FeatureBlock) and block.name == "mark"
    )
    manual.statements.insert(0, ast.Comment("# Automatic Code Start"))
    compiler = VariableFeatureCompiler(default_font, designspace, featureWriters=[])
    # Build both passes together so they share mark classes, including classes
    # whose anchors have variable coordinates.
    MarkFeatureWriter(features=["mark", "mkmk"]).write(designspace, features, compiler=compiler)

    generated = next(
        block for block in features.statements
        if isinstance(block, ast.FeatureBlock) and block.name == "mark" and block is not manual
    )
    # The other upright weights use the Bold reference's anchor-driven mark rules.
    condition = ast.ConditionsetStatement("AcademicUprightMarks", {"wght": (401, 700)})
    alternate = ast.VariationBlock("mark", condition.name)
    alternate.statements = generated.statements
    index = features.statements.index(generated)
    features.statements[index:index + 1] = [condition, alternate]
    text = features.asFea()
    for source in designspace.sources:
        source.font.features.text = text


SOURCE_LOADERS = {
    **dict.fromkeys(NOVEL_FAMILIES.values(), load_novel_source),
    **dict.fromkeys(ACADEMIC_FAMILIES.values(), load_academic_source),
}


def load_source(family, source):
    return SOURCE_LOADERS.get(family, GSFont)(source)
