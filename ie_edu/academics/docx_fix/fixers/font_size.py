"""Raise every font size below a minimum to that minimum (default 13 pt).

Sizes are stored in half-points (<w:sz w:val="26"/> is 13 pt) for Latin (sz) and complex-script
(szCs) text; both are raised. Covers the text parts (body, headers, footers, ...), styles and
numbering (list labels).
"""

from __future__ import annotations

from dataclasses import dataclass

from ie_edu.academics.docx_fix.ooxml import w
from ie_edu.academics.docx_fix.package import DocxPackage


@dataclass
class MinFontSizeFixer:
    min_pt: float = 13
    name: str = "minimum font size"

    def apply(self, pkg: DocxPackage) -> int:
        minimum = round(self.min_pt * 2)
        count = 0
        parts = pkg.story_parts() + [
            p for p in ("word/styles.xml", "word/numbering.xml") if pkg.has(p)
        ]
        for part in parts:
            root = pkg.xml(part)
            for tag in ("sz", "szCs"):
                for el in root.iter(w(tag)):
                    try:
                        value = int(el.get(w("val")))
                    except (TypeError, ValueError):
                        continue
                    if value < minimum:
                        el.set(w("val"), str(minimum))
                        count += 1
        return count
