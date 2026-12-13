"""Load a TABEE PI design workbook (sheets PO, TK, PI V3, and a course sheet) into one curriculum.

Run: bench --site <site> execute ie_edu.migration.import_pi_design.run --kwargs
  "{'path': '/abs/tabee_pi_design.xlsx', 'curriculum': 'BA-IEL-2023', 'academic_year': '2569',
    'course_sheet': 'IEL Major', 'course_aliases': {'Plant': '255448'}}"

Creates or updates POs, TKs and PIs, adds missing courses from the course sheet, and writes the PI
Assignment for the year from the "Direct 1" and "Direct 2" columns and the indirect measures from the
"Indirect" columns. Safe to run again.
"""

import re

import frappe


def _clean(v):
	return " ".join(str(v).split()) if v is not None else ""


def _rows(ws):
	rows = [[_clean(c) for c in r] for r in ws.iter_rows(values_only=True)]
	return [r for r in rows if any(r)]


def _upsert(doctype, curriculum, number, values):
	name = frappe.db.exists(doctype, {"curriculum": curriculum, "number": number})
	doc = frappe.get_doc(doctype, name) if name else frappe.new_doc(doctype)
	doc.update({"curriculum": curriculum, "number": number, **values})
	doc.save()
	return doc.name


def run(path, curriculum, academic_year, course_sheet="IEL Major", course_aliases=None):
	from openpyxl import load_workbook

	wb = load_workbook(path, data_only=True, read_only=True)
	log = []

	pos = {}
	for r in _rows(wb["PO"])[1:]:
		m = re.fullmatch(r"PO(\d+)", r[0])
		if not m:
			continue
		# columns: PO, TK, Capstone Required, Desc, Short Desc (Capstone Required may be blank)
		tk_refs, capstone, desc, short = r[1], r[2], r[3], r[4] if len(r) > 4 else ""
		pos[int(m.group(1))] = _upsert(
			"TABEE PO",
			curriculum,
			int(m.group(1)),
			{
				"tk_references": "" if tk_refs == "-" else tk_refs,
				"capstone_required": 1 if capstone.lower() == "yes" else 0,
				"description_th": desc,
				"short_description_th": short,
			},
		)
	tks = {}
	for r in _rows(wb["TK"])[1:]:
		if r[0].isdigit():
			tks[int(r[0])] = _upsert(
				"TABEE TK", curriculum, int(r[0]), {"description_th": r[1], "short_description_th": r[2]}
			)
	log.append(f"{len(pos)} POs, {len(tks)} TKs")

	courses = {}
	for r in _rows(wb[course_sheet])[1:]:
		if not re.fullmatch(r"\d{6}", r[0]):
			continue
		courses[r[2]] = r[0]
		base = re.sub(r"\s*\((New|Old)\)$", "", r[2])
		courses.setdefault(base, r[0])
		if not frappe.db.exists("Course", r[0]):
			frappe.get_doc(
				{
					"doctype": "Course",
					"course_number": r[0],
					"course_name_en": re.sub(r"\s*\(\d{4}\)$", "", r[1]),
				}
			).insert()
			log.append(f"added course {r[0]} {r[1]}")
	courses.update(course_aliases or {})

	ws = wb["PI V3"]
	header = [_clean(c) for c in next(ws.iter_rows(values_only=True))]
	col = {h: i for i, h in enumerate(header) if h}
	po_number, tk_number, assignments, indirect, pis = None, None, [], [], 0
	for raw in ws.iter_rows(min_row=2, values_only=True):
		r = [_clean(c) for c in raw]
		if r[col["_"]]:
			po_number = int(r[col["_"]])
		pi_label = r[col["PI"]]
		if not pi_label.startswith("PI"):
			continue
		tk_number = int(r[col["TK"]]) if r[col["TK"]].isdigit() else None
		number = pi_label[2:].strip()
		pi = _upsert(
			"TABEE PI",
			curriculum,
			number,
			{
				"po": pos[po_number],
				"tk": tks.get(tk_number) if tk_number else None,
				"description_th": r[col["Desc"]],
			},
		)
		pis += 1
		measures = {
			r[col[k]].lower() for k in header if k.lower().startswith(("indirect", "indrect")) and r[col[k]]
		}
		indirect.append((pi, int("exit survey" in measures), int("employer survey" in measures)))
		for key in ("Direct 1", "Direct 2"):
			abbr = r[col[key]]
			if not abbr:
				continue
			course = courses.get(abbr)
			if not course:
				log.append(f"PI {number}: unknown course '{abbr}' in {key}; skipped")
				continue
			assignments.append((course, pi))
	log.append(f"{pis} PIs")

	name = frappe.db.exists("TABEE PI Assignment", {"curriculum": curriculum, "academic_year": academic_year})
	doc = frappe.get_doc("TABEE PI Assignment", name) if name else frappe.new_doc("TABEE PI Assignment")
	doc.update({"curriculum": curriculum, "academic_year": academic_year})
	doc.set("assignments", [])
	for course, pi in sorted(set(assignments)):
		doc.append("assignments", {"course": course, "pi": pi})
	doc.set("indirect", [])
	for pi, exit_survey, employer_survey in indirect:
		doc.append("indirect", {"pi": pi, "exit_survey": exit_survey, "employer_survey": employer_survey})
	doc.save()
	log.append(
		f"PI Assignment {doc.name}: {len(doc.assignments)} course-PI pairs, "
		f"{sum(e for _, e, _ in indirect)} PIs with Exit Survey, {sum(m for *_, m in indirect)} with Employer Survey"
	)
	frappe.db.commit()
	return log
