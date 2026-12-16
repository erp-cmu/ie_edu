"""Shared WordprocessingML helpers."""

from __future__ import annotations

from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"


def w(tag: str) -> str:
    """'rPr' -> '{w-namespace}rPr' (also works for attribute names)."""
    return f"{{{W_NS}}}{tag}"


# Schema order of <w:rPr> children (ECMA-376 CT_RPr). Word rejects files whose
# rPr children are out of order, so new children must be inserted in place.
RPR_ORDER = [
    "rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike",
    "dstrike", "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid",
    "vanish", "webHidden", "color", "spacing", "w", "kern", "position", "sz",
    "szCs", "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign",
    "rtl", "cs", "em", "lang", "eastAsianLayout", "specVanish", "oMath",
]  # fmt: skip
_RPR_RANK = {w(t): i for i, t in enumerate(RPR_ORDER)}


def get_or_add_rpr(run: etree._Element) -> etree._Element:
    rpr = run.find(w("rPr"))
    if rpr is None:
        rpr = etree.Element(w("rPr"))
        run.insert(0, rpr)
    return rpr


def get_or_add_child(rpr: etree._Element, tag: str) -> etree._Element:
    """Return rPr/<tag>, creating it at its schema-correct position."""
    existing = rpr.find(w(tag))
    if existing is not None:
        return existing
    new = etree.Element(w(tag))
    rank = _RPR_RANK[w(tag)]
    for child in rpr:
        if _RPR_RANK.get(child.tag, -1) > rank:
            child.addprevious(new)
            return new
    rpr.append(new)
    return new


def run_text(run: etree._Element) -> str:
    return "".join(t.text or "" for t in run.iter(w("t")))


def is_off(el: etree._Element) -> bool:
    """True for a toggle property explicitly switched off, e.g. <w:strike w:val="0"/>."""
    return el.get(w("val")) in ("0", "false", "off")
