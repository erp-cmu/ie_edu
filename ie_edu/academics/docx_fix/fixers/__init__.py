from ie_edu.academics.docx_fix.fixers.base import Fixer
from ie_edu.academics.docx_fix.fixers.checkboxes import CheckboxSymbolFixer
from ie_edu.academics.docx_fix.fixers.embedded_fonts import EmbeddedFontRemover
from ie_edu.academics.docx_fix.fixers.font_size import MinFontSizeFixer
from ie_edu.academics.docx_fix.fixers.fonts import FontFixer
from ie_edu.academics.docx_fix.fixers.google_docs_cleanup import GoogleDocsCleanup
from ie_edu.academics.docx_fix.fixers.justification import ThaiJustificationFixer
from ie_edu.academics.docx_fix.fixers.thai_complex_script import ThaiComplexScriptFixer

__all__ = [
    "Fixer",
    "CheckboxSymbolFixer",
    "EmbeddedFontRemover",
    "FontFixer",
    "MinFontSizeFixer",
    "GoogleDocsCleanup",
    "ThaiJustificationFixer",
    "ThaiComplexScriptFixer",
]
