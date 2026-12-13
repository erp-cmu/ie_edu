# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

"""The PI design as the committee's worksheet shows it: one row per PI with its PO, TK, direct courses and
indirect measures, or a course-PI matrix. Problems are listed in the Check column."""

import re

import frappe
from frappe import _

from ie_edu.tabee.utils import pi_sort_key

PI_MAP, MATRIX = "PI Map", "Course-PI Matrix"


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not (filters.curriculum and filters.academic_year):
		return [], []
	data = _load(filters.curriculum, filters.academic_year)
	if filters.view == MATRIX:
		return _matrix(data)
	return _pi_map(data)


def _short(row):
	return row.short_description_th or row.description_th


def _load(curriculum, academic_year):
	pos = {
		r.name: r
		for r in frappe.get_all(
			"TABEE PO",
			{"curriculum": curriculum},
			["name", "number", "short_description_th", "description_th"],
		)
	}
	tks = {
		r.name: r
		for r in frappe.get_all(
			"TABEE TK",
			{"curriculum": curriculum},
			["name", "number", "short_description_th", "description_th"],
		)
	}
	pis = sorted(
		frappe.get_all(
			"TABEE PI", {"curriculum": curriculum}, ["name", "number", "po", "tk", "description_th"]
		),
		key=lambda r: pi_sort_key(r.name),
	)
	assignment = frappe.db.exists(
		"TABEE PI Assignment", {"curriculum": curriculum, "academic_year": academic_year}
	)
	pairs, indirect = [], {}
	if assignment:
		doc = frappe.get_doc("TABEE PI Assignment", assignment)
		pairs = [(r.course, r.pi) for r in doc.assignments]
		indirect = {r.pi: r for r in doc.indirect}
	courses = {
		r.name: r
		for r in frappe.get_all(
			"Course",
			{"name": ["in", list({c for c, _ in pairs}) or [""]]},
			["name", "abbreviation", "course_name_en"],
		)
	}
	return frappe._dict(
		pos=pos, tks=tks, pis=pis, pairs=pairs, indirect=indirect, courses=courses, assignment=assignment
	)


def _course_label(courses, course):
	c = courses.get(course)
	return f"{course} {c.abbreviation}" if c and c.abbreviation else course


def _pi_map(d):
	direct = {}
	for course, pi in d.pairs:
		direct.setdefault(pi, []).append(course)
	width = max([2, *(len(v) for v in direct.values())])

	columns = [
		{"fieldname": "po", "label": _("PO"), "fieldtype": "Data", "width": 60},
		{"fieldname": "po_description", "label": _("PO Description"), "fieldtype": "Data", "width": 220},
		{"fieldname": "tk", "label": _("TK"), "fieldtype": "Data", "width": 50},
		{"fieldname": "tk_description", "label": _("TK Description"), "fieldtype": "Data", "width": 220},
		{"fieldname": "pi", "label": _("PI"), "fieldtype": "Data", "width": 90},
		{"fieldname": "pi_description", "label": _("PI Description"), "fieldtype": "Data", "width": 320},
		*[
			{
				"fieldname": f"direct_{i}",
				"label": _("Direct {0}").format(i),
				"fieldtype": "Data",
				"width": 130,
			}
			for i in range(1, width + 1)
		],
		{"fieldname": "indirect_1", "label": _("Indirect 1"), "fieldtype": "Data", "width": 110},
		{"fieldname": "indirect_2", "label": _("Indirect 2"), "fieldtype": "Data", "width": 130},
		{"fieldname": "check", "label": _("Check"), "fieldtype": "Data", "width": 260},
	]

	rows, last_po, last_tk, problems_total = [], None, None, 0
	for pi in d.pis:
		po, tk = d.pos.get(pi.po), d.tks.get(pi.tk) if pi.tk else None
		new_po = pi.po != last_po
		row = {
			"po": f"PO{po.number}" if new_po and po else "",
			"po_description": _short(po) if new_po and po else "",
			"tk": str(tk.number) if tk and (new_po or pi.tk != last_tk) else "",
			"tk_description": _short(tk) if tk and (new_po or pi.tk != last_tk) else "",
			"pi": f"PI {pi.number}",
			"pi_description": pi.description_th,
		}
		last_po, last_tk = pi.po, pi.tk
		courses = sorted(direct.get(pi.name, []))
		for i, course in enumerate(courses, start=1):
			row[f"direct_{i}"] = _course_label(d.courses, course)
		ind = d.indirect.get(pi.name)
		row["indirect_1"] = _("Exit Survey") if ind and ind.exit_survey else ""
		row["indirect_2"] = _("Employer Survey") if ind and ind.employer_survey else ""

		problems = []
		if not courses:
			problems.append(_("no direct course"))
		if not ind or not (ind.exit_survey or ind.employer_survey):
			problems.append(_("no indirect measure"))
		row["check"] = "; ".join(problems)
		problems_total += bool(problems)
		rows.append(row)

	summary = [
		{"label": _("PIs"), "value": len(d.pis), "indicator": "Blue"},
		{"label": _("Course-PI pairs"), "value": len(d.pairs), "indicator": "Blue"},
		{"label": _("Courses"), "value": len({c for c, _ in d.pairs}), "indicator": "Blue"},
		{
			"label": _("PIs with a note"),
			"value": problems_total,
			"indicator": "Orange" if problems_total else "Green",
		},
	]
	return columns, rows, _message(d), None, summary


def _matrix(d):
	assigned = set(d.pairs)
	courses = sorted({c for c, _ in d.pairs})
	pi_field = {pi.name: "pi_" + re.sub(r"\W+", "_", pi.number).strip("_") for pi in d.pis}

	columns = [
		{"fieldname": "course", "label": _("Course"), "fieldtype": "Data", "width": 140},
		{"fieldname": "course_name", "label": _("Course Name"), "fieldtype": "Data", "width": 220},
		{"fieldname": "pi_count", "label": _("PIs"), "fieldtype": "Int", "width": 60},
		*[
			{"fieldname": pi_field[pi.name], "label": f"PI {pi.number}", "fieldtype": "Data", "width": 70}
			for pi in d.pis
		],
	]
	rows = []
	for course in courses:
		row = {
			"course": _course_label(d.courses, course),
			"course_name": d.courses[course].course_name_en if course in d.courses else "",
			"pi_count": sum(1 for pi in d.pis if (course, pi.name) in assigned),
		}
		for pi in d.pis:
			row[pi_field[pi.name]] = "✓" if (course, pi.name) in assigned else ""
		rows.append(row)

	totals = {"course": _("Courses per PI"), "bold": 1}
	exit_row = {"course": _("Exit Survey"), "bold": 1}
	employer_row = {"course": _("Employer Survey"), "bold": 1}
	for pi in d.pis:
		totals[pi_field[pi.name]] = str(sum(1 for c, p in d.pairs if p == pi.name))
		ind = d.indirect.get(pi.name)
		exit_row[pi_field[pi.name]] = "✓" if ind and ind.exit_survey else ""
		employer_row[pi_field[pi.name]] = "✓" if ind and ind.employer_survey else ""
	rows += [{}, totals, exit_row, employer_row]
	return columns, rows, _message(d)


def _message(d):
	if not d.assignment:
		return _("There is no PI Assignment for this curriculum and year; only the PIs are shown.")
	return None
