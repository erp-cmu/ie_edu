"""Change justified paragraphs ("both") to Thai Distributed ("thaiDistribute"),
which spaces Thai text correctly when justifying."""

from __future__ import annotations

from dataclasses import dataclass

from ie_edu.academics.docx_fix.ooxml import w
from ie_edu.academics.docx_fix.package import DocxPackage


@dataclass
class ThaiJustificationFixer:
    from_value: str = "both"
    to_value: str = "thaiDistribute"
    name: str = "thai justification"

    def apply(self, pkg: DocxPackage) -> int:
        count = 0
        parts = pkg.story_parts() + [
            p for p in ("word/styles.xml", "word/numbering.xml") if pkg.has(p)
        ]
        for part in parts:
            for jc in pkg.xml(part).iter(w("jc")):
                # Only paragraph alignment; <w:jc> in table properties is different.
                if jc.getparent().tag != w("pPr"):
                    continue
                if jc.get(w("val")) == self.from_value:
                    jc.set(w("val"), self.to_value)
                    count += 1
        return count
