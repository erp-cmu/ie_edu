"""Replace Unicode check-box / tick characters with Word symbol characters.

Google Docs (and some copy/paste paths) store check boxes as Unicode text such
as U+2611 '☑', but give the run a symbol font like Wingdings 2 that has no glyph
at that code point, so Word shows an empty box. Word's own check boxes are
<w:sym w:font="Wingdings 2" w:char="F052"/>, which render reliably.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from lxml import etree

from ie_edu.academics.docx_fix.ooxml import w
from ie_edu.academics.docx_fix.package import DocxPackage

XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

# Unicode char -> (symbol font, char code) as Word itself inserts them.
DEFAULT_SYMBOLS: dict[str, tuple[str, str]] = {
    "□": ("Wingdings", "F06F"),    # □ white square      -> empty box
    "☐": ("Wingdings", "F06F"),    # ☐ ballot box        -> empty box
    "☑": ("Wingdings 2", "F052"),  # ☑ box with check    -> ticked box
    "☒": ("Wingdings 2", "F054"),  # ☒ box with X        -> crossed box
    "✓": ("Wingdings 2", "F050"),  # ✓ check mark
    "✔": ("Wingdings", "F0FC"),    # ✔ heavy check mark
    "✗": ("Wingdings", "F0FB"),    # ✗ ballot X
    "✘": ("Wingdings", "F0FB"),    # ✘ heavy ballot X
    # TH SarabunPSK draws these wrongly (e.g. ● shows as "Ế" until the cursor
    # touches it), so they must not end up in the Thai font.
    "●": ("Wingdings", "F06C"),    # ● black circle
    "○": ("Wingdings", "F0A1"),    # ○ white circle
}  # fmt: skip


@dataclass
class CheckboxSymbolFixer:
    symbols: dict[str, tuple[str, str]] = field(
        default_factory=lambda: dict(DEFAULT_SYMBOLS)
    )
    name: str = "checkbox symbols"

    def apply(self, pkg: DocxPackage) -> int:
        count = 0
        for part in pkg.story_parts():
            for run in list(pkg.xml(part).iter(w("r"))):
                count += self._fix_run(run)
        return count

    def _fix_run(self, run: etree._Element) -> int:
        texts = run.findall(w("t"))
        if not any(any(c in self.symbols for c in (t.text or "")) for t in texts):
            return 0

        rpr = run.find(w("rPr"))
        # Split the run's content into a flat list of "pieces": either an
        # existing child element (tab, br, ...) or a ('sym', char) marker.
        pieces: list = []
        replaced = 0
        for child in run:
            if child is rpr:
                continue
            if child.tag != w("t"):
                pieces.append(child)
                continue
            buf = ""
            for ch in child.text or "":
                if ch in self.symbols:
                    if buf:
                        pieces.append(_make_t(buf))
                        buf = ""
                    pieces.append(("sym", ch))
                    replaced += 1
                else:
                    buf += ch
            if buf:
                pieces.append(_make_t(buf))

        # Rebuild: each symbol gets its own run; other content is grouped.
        new_runs: list[etree._Element] = []
        current = None
        for piece in pieces:
            if isinstance(piece, tuple):
                font, code = self.symbols[piece[1]]
                r = _clone_run_shell(run, rpr)
                sym = etree.SubElement(r, w("sym"))
                sym.set(w("font"), font)
                sym.set(w("char"), code)
                new_runs.append(r)
                current = None
            else:
                if current is None:
                    current = _clone_run_shell(run, rpr)
                    new_runs.append(current)
                current.append(piece)

        for r in new_runs:
            run.addprevious(r)
        run.getparent().remove(run)
        return replaced


def _make_t(text: str) -> etree._Element:
    t = etree.Element(w("t"))
    t.text = text
    if text != text.strip():
        t.set(XML_SPACE, "preserve")
    return t


def _clone_run_shell(run: etree._Element, rpr) -> etree._Element:
    r = etree.Element(run.tag, attrib=dict(run.attrib), nsmap=run.nsmap)
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    return r
