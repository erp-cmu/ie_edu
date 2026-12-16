"""Remove embedded font files and turn off font embedding."""

from __future__ import annotations

import posixpath
from dataclasses import dataclass

from ie_edu.academics.docx_fix.ooxml import CT_NS, w
from ie_edu.academics.docx_fix.package import CONTENT_TYPES, DocxPackage

FONT_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/font"
SETTINGS_TAGS = ("embedTrueTypeFonts", "embedSystemFonts", "saveSubsetFonts")
FONT_TABLE_EMBED_TAGS = ("embedRegular", "embedBold", "embedItalic", "embedBoldItalic")


@dataclass
class EmbeddedFontRemover:
    name: str = "embedded fonts"

    def apply(self, pkg: DocxPackage) -> int:
        # 1. Settings: stop Word from re-embedding on next save.
        if pkg.has("word/settings.xml"):
            settings = pkg.xml("word/settings.xml")
            for tag in SETTINGS_TAGS:
                for el in settings.findall(w(tag)):
                    settings.remove(el)

        # 2. Font table: drop references to embedded font data.
        font_table = "word/fontTable.xml"
        if pkg.has(font_table):
            for tag in FONT_TABLE_EMBED_TAGS:
                for el in list(pkg.xml(font_table).iter(w(tag))):
                    el.getparent().remove(el)

        # 3. Relationships + the font binaries themselves.
        removed: list[str] = []
        rels_name = DocxPackage.rels_name(font_table)
        if pkg.has(rels_name):
            rels = pkg.xml(rels_name)
            for rel in list(rels):
                if rel.get("Type") == FONT_REL_TYPE:
                    target = posixpath.normpath(
                        posixpath.join(posixpath.dirname(font_table), rel.get("Target"))
                    )
                    pkg.remove(target)
                    removed.append(target)
                    rels.remove(rel)
            if len(rels) == 0:
                pkg.remove(rels_name)

        # 4. Content types: drop overrides pointing at removed parts.
        if removed:
            ct = pkg.xml(CONTENT_TYPES)
            gone = {"/" + p for p in removed}
            for ov in list(ct.iter(f"{{{CT_NS}}}Override")):
                if ov.get("PartName") in gone:
                    ct.remove(ov)
        return len(removed)
