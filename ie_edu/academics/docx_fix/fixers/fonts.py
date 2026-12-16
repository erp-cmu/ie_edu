"""Set every font in the document (body, headers/footers, styles, lists) to one font.

Exception: symbol fonts (Wingdings, Symbol, ...) are kept where they draw actual
characters, i.e. on runs that contain text and on list bullets in
numbering.xml/styles.xml, because those characters only exist in the symbol
font. Word check boxes (<w:sym>) carry their own font and are not affected.
"""

from __future__ import annotations

from dataclasses import dataclass

from ie_edu.academics.docx_fix.ooxml import get_or_add_child, run_text, w
from ie_edu.academics.docx_fix.package import DocxPackage

SYMBOL_FONTS = {
    "symbol", "wingdings", "wingdings 2", "wingdings 3", "webdings",
    "marlett", "mt extra",
}  # fmt: skip

FONT_SLOTS = ("ascii", "hAnsi", "eastAsia", "cs")
THEME_ATTRS = ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme")


@dataclass
class FontFixer:
    font: str = "TH SarabunPSK"
    name: str = "font"

    def apply(self, pkg: DocxPackage) -> int:
        count = 0
        for part in pkg.story_parts():
            for rfonts in pkg.xml(part).iter(w("rFonts")):
                run = _owning_run(rfonts)
                keep_symbol = run is not None and run_text(run) != ""
                count += self._set(rfonts, keep_symbol)
        for part in ("word/styles.xml", "word/numbering.xml"):
            if pkg.has(part):
                for rfonts in pkg.xml(part).iter(w("rFonts")):
                    count += self._set(rfonts, keep_symbol=True)
        count += self._fix_doc_default(pkg)
        return count

    def _set(self, rfonts, keep_symbol: bool) -> int:
        current = {rfonts.get(w(s)) for s in FONT_SLOTS} - {None}
        if keep_symbol and any(f.lower() in SYMBOL_FONTS for f in current):
            return 0
        changed = False
        for attr in THEME_ATTRS:
            if rfonts.get(w(attr)) is not None:
                del rfonts.attrib[w(attr)]
                changed = True
        for slot in FONT_SLOTS:
            if rfonts.get(w(slot)) != self.font:
                rfonts.set(w(slot), self.font)
                changed = True
        return int(changed)

    def _fix_doc_default(self, pkg: DocxPackage) -> int:
        if not pkg.has("word/styles.xml"):
            return 0
        styles = pkg.xml("word/styles.xml")
        rpr = styles.find(f"{w('docDefaults')}/{w('rPrDefault')}/{w('rPr')}")
        if rpr is None:
            return 0
        if rpr.find(w("rFonts")) is not None:
            return 0  # already handled by the styles.xml pass above
        return self._set(get_or_add_child(rpr, "rFonts"), keep_symbol=False)


def _owning_run(rfonts):
    rpr = rfonts.getparent()
    if rpr is None or rpr.tag != w("rPr"):
        return None
    parent = rpr.getparent()
    return parent if parent is not None and parent.tag == w("r") else None
