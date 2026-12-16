"""Remove redundant "explicitly off" run properties that Google Docs exports
(e.g. <w:rtl w:val="0"/>, <w:smallCaps w:val="0"/>, <w:vertAlign w:val="baseline"/>).

They don't change how the text looks, but they clutter the file and (rtl=0)
interfere with Thai being handled as complex script. Highlights are NOT touched.
"""

from __future__ import annotations

from dataclasses import dataclass

from ie_edu.academics.docx_fix.ooxml import is_off, w
from ie_edu.academics.docx_fix.package import DocxPackage

OFF_TOGGLES = ("rtl", "smallCaps", "caps", "strike", "dstrike")


@dataclass
class GoogleDocsCleanup:
    name: str = "google docs cleanup"

    def apply(self, pkg: DocxPackage) -> int:
        count = 0
        for part in pkg.story_parts():
            for rpr in pkg.xml(part).iter(w("rPr")):
                for el in list(rpr):
                    if _is_redundant(el):
                        rpr.remove(el)
                        count += 1
        return count


def _is_redundant(el) -> bool:
    tag = el.tag
    if tag in {w(t) for t in OFF_TOGGLES}:
        return is_off(el)
    if tag == w("vertAlign"):
        return el.get(w("val")) == "baseline"
    if tag == w("shd"):
        return (
            el.get(w("val")) == "clear"
            and el.get(w("fill")) in (None, "auto")
            and el.get(w("color")) in (None, "auto")
        )
    return False
