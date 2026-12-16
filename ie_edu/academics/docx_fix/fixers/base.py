from __future__ import annotations

from typing import Protocol

from ie_edu.academics.docx_fix.package import DocxPackage


class Fixer(Protocol):
    """A single correction step.

    To add a new fix: create a module in this folder with a class that has a
    `name` and an `apply(pkg) -> int` method (returning how many things it
    changed), then add an instance to FIXERS in main.py.
    """

    name: str

    def apply(self, pkg: DocxPackage) -> int: ...
