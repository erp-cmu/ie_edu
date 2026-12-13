"""Read the registrar's student export and match students to curricula.

Only the columns in COLUMNS are read; citizen ID, birthday, mobile and school history are ignored.
"""

import re

import frappe
from frappe import _

COLUMNS = {
	"ID": "student_id",
	"PRENAME": "prename",
	"NAME": "firstname_th",
	"SNAME": "lastname_th",
	"ENAME": "name_en",
	"EMAIL": "email",
	"MAJOR": "major",
	"LEVEL": "level",
	"GROUP": "program_group",
	"PLAN": "plan",
	"YEAR_ADMIT": "year_admitted",
	"SEMESTER_ADMIT": "semester_admitted",
}
REQUIRED = ["ID", "NAME", "SNAME", "MAJOR", "LEVEL"]


def _clean(value):
	if value is None:
		return ""
	return " ".join(str(value).split())


def read_rows(file_url: str) -> list[dict]:
	"""Return one dict per student row, keyed by Student fieldnames."""
	from openpyxl import load_workbook

	file_doc = frappe.get_doc("File", {"file_url": file_url})
	path = file_doc.get_full_path()
	if not path.lower().endswith(".xlsx"):
		frappe.throw(_("Please upload the registrar export as an .xlsx file."))
	ws = load_workbook(path, read_only=True, data_only=True).worksheets[0]

	header, rows = None, []
	for raw in ws.iter_rows(values_only=True):
		cells = [_clean(c) for c in raw]
		if header is None:
			if cells and cells[0].upper() == "ID":
				header = [c.upper() for c in cells]
				missing = [c for c in REQUIRED if c not in header]
				if missing:
					frappe.throw(_("The file is missing columns: {0}").format(", ".join(missing)))
			continue
		if not any(cells):
			continue
		record = {}
		for col, field in COLUMNS.items():
			if col in header:
				idx = header.index(col)
				record[field] = cells[idx] if idx < len(cells) else ""
		rows.append(record)
	if header is None:
		frappe.throw(_("No header row starting with ID was found."))
	return rows


def load_matchers() -> list[dict]:
	return frappe.db.sql(
		"""select c.name as curriculum, c.revision_year_th, m.major, m.level
		from `tabCurriculum Registrar Match` m join `tabCurriculum` c on c.name = m.parent
		where m.parenttype = 'Curriculum' and c.active = 1""",
		as_dict=True,
	)


def admit_year(row: dict) -> int | None:
	"""Buddhist year admitted: YEAR_ADMIT, else the first two digits of the student ID (69... = 2569)."""
	if re.fullmatch(r"\d{4}", row.get("year_admitted") or ""):
		return int(row["year_admitted"])
	sid = row.get("student_id") or ""
	return 2500 + int(sid[:2]) if re.fullmatch(r"\d{9}", sid) else None


def match_curriculum(row: dict, matchers: list[dict]) -> tuple[str | None, str | None]:
	"""Return (curriculum, problem).

	A curriculum is revised about every five years; each revision is its own Curriculum record. Among the
	records whose match rows fit the student's major and level, the student gets the latest
	revision on or before the year they were admitted.
	"""
	year = admit_year(row)
	fits = {}
	for m in matchers:
		if _clean(m.major) != row.get("major") or m.level != row.get("level"):
			continue
		fits[m.curriculum] = m.revision_year_th
	if not fits:
		return None, "no curriculum matches"
	if year is None:
		return None, "year admitted unknown"
	eligible = {c: r for c, r in fits.items() if r <= year}
	if not eligible:
		return None, f"admitted {year}, before the earliest revision ({min(fits.values())})"
	latest = max(eligible.values())
	chosen = sorted(c for c, r in eligible.items() if r == latest)
	if len(chosen) > 1:
		return None, "several curricula match: " + ", ".join(chosen)
	return chosen[0], None
