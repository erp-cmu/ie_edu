"""Mark Thai text as complex script, the way Word does when you type Thai.

For every run containing Thai characters:
  * add <w:cs/>               (use complex-script formatting for the run)
  * set <w:lang w:bidi="th-TH"/>
and set the document default complex-script language to th-TH.

With <w:cs/>, Word formats the *whole* run with the complex-script properties
(bCs, iCs, szCs). For runs that mix Thai with Latin text, any missing bCs/iCs/szCs
is copied from b/i/sz so the Latin part keeps its look.
"""

from __future__ import annotations

from dataclasses import dataclass

from ie_edu.academics.docx_fix.ooxml import get_or_add_child, get_or_add_rpr, run_text, w
from ie_edu.academics.docx_fix.package import DocxPackage


def has_thai(text: str) -> bool:
    return any("฀" <= c <= "๿" for c in text)


def has_latin(text: str) -> bool:
    return any(c.isascii() and c.isalnum() for c in text)


@dataclass
class ThaiComplexScriptFixer:
    lang: str = "th-TH"
    name: str = "thai complex script"

    def apply(self, pkg: DocxPackage) -> int:
        count = 0
        for part in pkg.story_parts():
            for run in pkg.xml(part).iter(w("r")):
                text = run_text(run)
                if not has_thai(text):
                    continue
                rpr = get_or_add_rpr(run)
                changed = False
                if rpr.find(w("cs")) is None:
                    get_or_add_child(rpr, "cs")
                    changed = True
                lang = get_or_add_child(rpr, "lang")
                if lang.get(w("bidi")) != self.lang:
                    lang.set(w("bidi"), self.lang)
                    changed = True
                if has_latin(text):
                    for src, dst in (("b", "bCs"), ("i", "iCs"), ("sz", "szCs")):
                        s = rpr.find(w(src))
                        if s is not None and rpr.find(w(dst)) is None:
                            d = get_or_add_child(rpr, dst)
                            for k, v in s.attrib.items():
                                d.set(k, v)
                count += changed
        count += self._fix_doc_default(pkg)
        return count

    def _fix_doc_default(self, pkg: DocxPackage) -> int:
        if not pkg.has("word/styles.xml"):
            return 0
        styles = pkg.xml("word/styles.xml")
        doc_defaults = styles.find(w("docDefaults"))
        if doc_defaults is None:
            return 0
        rpr_default = doc_defaults.find(w("rPrDefault"))
        if rpr_default is None:
            return 0
        rpr = rpr_default.find(w("rPr"))
        if rpr is None:
            return 0
        lang = get_or_add_child(rpr, "lang")
        if lang.get(w("bidi")) == self.lang:
            return 0
        lang.set(w("bidi"), self.lang)
        return 1
