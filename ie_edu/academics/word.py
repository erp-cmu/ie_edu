"""Word files from docxtpl templates (blank university forms with Jinja tags), shared by every module.

Text values are escaped. Multi-line text in a cell is passed as `lines(text)` (line breaks kept); text
the form shows one paragraph per line (numbered references, lecturers) as `paras(text)`, looped with
`{%p for %}` in the template. Every file then goes through `docx_fix` (Thai complex script, TH SarabunPSK,
Word check-box symbols for ☐ ☑ ✓ ●). Templates are edited in Word: keep each tag in one piece (type it in
one go, do not format part of it).
"""

import io

import frappe
from docxtpl import DocxTemplate, Listing

from ie_edu.academics import docx_fix

RANKS_EN = {
	"assistant_professor": "Assistant Professor",
	"associate_professor": "Associate Professor",
	"professor": "Professor",
	"professor_emeritus": "Professor Emeritus",
	"professor_practice": "Professor of Practice",
}


def lines(text) -> Listing | str:
	"""Multi-line text for a template: line breaks kept, blank lines at the ends dropped."""
	text = (text or "").strip()
	return Listing(text) if text else ""


def paras(*texts) -> list[str]:
	"""Non-empty lines of one or more texts, one paragraph each in the template."""
	return [line.strip() for text in texts for line in (text or "").splitlines() if line.strip()]


def num(value, places: int = 2) -> str:
	"""A number as forms print it: blank when missing, whole numbers without decimals."""
	if value is None or value == "":
		return ""
	value = float(value)
	if value.is_integer():
		return str(int(value))
	return f"{value:.{places}f}"


def dec(value, places: int = 2) -> str:
	"""A measured value (average, mean, SD, percentage) with fixed decimals; blank when missing."""
	if value is None or value == "":
		return ""
	return f"{float(value):.{places}f}"


def faculty_title_en(faculty: str) -> str:
	"""'Associate Professor Firstname Lastname, Ph.D.' as the university forms write lecturers."""
	f = frappe.db.get_value(
		"IE Faculty",
		faculty,
		["academic_rank", "full_name_en", "full_name_th", "name_suffix_en"],
		as_dict=True,
	)
	if not f:
		return faculty
	name = f.full_name_en or f.full_name_th or faculty
	rank = RANKS_EN.get(f.academic_rank or "")
	return f"{rank + ' ' if rank else ''}{name}{', ' + f.name_suffix_en if f.name_suffix_en else ''}"


def render(template_path: str, context: dict) -> bytes:
	tpl = DocxTemplate(template_path)
	tpl.render(context, autoescape=True)
	out = io.BytesIO()
	tpl.save(out)
	return docx_fix.fix(out.getvalue())


def send(content: bytes, filename: str):
	"""Return the file as the response of a whitelisted method (opened with GET)."""
	frappe.response.filename = filename
	frappe.response.filecontent = content
	frappe.response.type = "download"
