"""Minimal read/modify/write access to the parts inside a .docx (zip) file.

We work on the raw OOXML with lxml rather than through python-docx, because the
fixers need to touch parts python-docx doesn't expose (fontTable, settings,
numbering, embedded font binaries, content types).
"""

from __future__ import annotations

import io
import posixpath
import re
import zipfile
from pathlib import Path

from lxml import etree

CONTENT_TYPES = "[Content_Types].xml"

# Parts that contain document text (runs/paragraphs).
_STORY_RE = re.compile(
    r"^word/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml$"
)


class DocxPackage:
    def __init__(self, source: Path | bytes):
        """`source` is a file path or the bytes of a .docx file."""
        self.path = None if isinstance(source, bytes) else Path(source)
        self._blobs: dict[str, bytes] = {}
        self._infos: dict[str, zipfile.ZipInfo] = {}
        self._trees: dict[str, etree._ElementTree] = {}
        with zipfile.ZipFile(io.BytesIO(source) if isinstance(source, bytes) else self.path) as zf:
            for info in zf.infolist():
                self._infos[info.filename] = info
                self._blobs[info.filename] = zf.read(info)

    # ---- part access -------------------------------------------------
    @property
    def part_names(self) -> list[str]:
        return list(self._blobs)

    def has(self, name: str) -> bool:
        return name in self._blobs

    def xml(self, name: str) -> etree._Element:
        """Parsed root element of an XML part (cached; changes are saved on write)."""
        if name not in self._trees:
            parser = etree.XMLParser(remove_blank_text=False, resolve_entities=False)
            self._trees[name] = etree.ElementTree(
                etree.fromstring(self._blobs[name], parser)
            )
        return self._trees[name].getroot()

    def remove(self, name: str) -> None:
        self._blobs.pop(name, None)
        self._infos.pop(name, None)
        self._trees.pop(name, None)

    def story_parts(self) -> list[str]:
        """document, headers, footers, footnotes, endnotes, comments."""
        return [n for n in self._blobs if _STORY_RE.match(n)]

    @staticmethod
    def rels_name(part: str) -> str:
        d, f = posixpath.split(part)
        return posixpath.join(d, "_rels", f + ".rels")

    # ---- output -----------------------------------------------------
    def save(self, out_path: Path) -> None:
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(self.to_bytes())

    def to_bytes(self) -> bytes:
        for name, tree in self._trees.items():
            if name in self._blobs:
                self._blobs[name] = etree.tostring(
                    tree, xml_declaration=True, encoding="UTF-8", standalone=True
                )
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, blob in self._blobs.items():
                info = self._infos[name]
                new = zipfile.ZipInfo(name, date_time=info.date_time)
                new.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(new, blob)
        return out.getvalue()
