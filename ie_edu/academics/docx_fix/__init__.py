"""Fix generated Thai .docx files to the house format: Word check-box symbols, Thai runs as complex
script (lang th-TH), every font TH SarabunPSK at 13 pt or more, justified paragraphs left-aligned, no embedded fonts, no
redundant "off" properties.

Taken from the department's `docx_corrector` tool (run there on faculty-made files); here it runs on
every file the system generates. The fixers work on raw OOXML with lxml; formatted with the tool's own
style (spaces), so this folder is excluded from the app's formatter.
"""

from ie_edu.academics.docx_fix.fixers import (
	CheckboxSymbolFixer,
	EmbeddedFontRemover,
	FontFixer,
	MinFontSizeFixer,
	GoogleDocsCleanup,
	ThaiComplexScriptFixer,
	ThaiJustificationFixer,
)
from ie_edu.academics.docx_fix.package import DocxPackage

FONT = "TH SarabunPSK"
MIN_FONT_PT = 13  # no text smaller than this


def fix(content: bytes, font: str = FONT) -> bytes:
	"""Run every fixer, in the order the tool uses, and return the fixed file."""
	pkg = DocxPackage(content)
	for fixer in (
		CheckboxSymbolFixer(),  # ☐ ☑ ✓ ● text -> Word symbol characters
		ThaiComplexScriptFixer(),  # Thai runs -> complex script, lang th-TH
		FontFixer(font=font),  # every font -> TH SarabunPSK
		MinFontSizeFixer(min_pt=MIN_FONT_PT),  # nothing below 13 pt
		# Justified paragraphs -> left. Thai Distributed (the tool's choice for faculty-typed files) stretches
		# a line that ends in a line break across the whole width in Word, and generated text has such
		# breaks (a CLO's Thai line, then its English line), so generated files use left alignment.
		*(ThaiJustificationFixer(from_value=v, to_value="left") for v in ("both", "distribute", "thaiDistribute")),
		EmbeddedFontRemover(),  # drop embedded font files
		GoogleDocsCleanup(),  # drop redundant rtl=0 / smallCaps=0 / ...
	):
		fixer.apply(pkg)
	return pkg.to_bytes()
