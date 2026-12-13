"""Package compiled OpenType faces into a collection."""

from fontTools.ttLib import TTCollection, TTFont


def build_otc(faces, output):
    with TTCollection() as collection:
        for face in faces:
            collection.fonts.append(TTFont(face, recalcTimestamp=False))
        collection.save(output)
