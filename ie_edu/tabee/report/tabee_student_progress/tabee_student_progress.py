# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

"""Student CLO levels from submitted score collections, rolled up by PI. With a student: every CLO level
by year and course. Without one: one row per student, one column per PI (average whole level).
Students from another curriculum are left out, as they are in CLO results."""

import math
import re

import frappe
from frappe import _

from ie_edu.tabee.analysis import curriculum_pis, pi_label
from ie_edu.tabee.utils import pass_rules, to_whole_level


def _levels(curriculum, student=None, academic_year=None):
	conditions = ["p.curriculum = %(curriculum)s", "sc.docstatus = 1", "r.other_curriculum = 0"]
	if student:
		conditions.append("r.student = %(student)s")
	if academic_year:
		conditions.append("p.academic_year = %(academic_year)s")
	return frappe.db.sql(
		f"""
		select r.student, st.full_name_th as student_name, p.academic_year, p.semester, p.course,
			p.course_name, sc.clo_number, c.pi, r.level, sc.name as score_collection
		from `tabTABEE Score Collection Row` r
		join `tabTABEE Score Collection` sc on sc.name = r.parent
		join `tabTABEE Course Portfolio` p on p.name = sc.portfolio
		left join `tabTABEE Course Portfolio CLO` c
			on c.parent = p.name and c.parenttype = 'TABEE Course Portfolio' and c.clo_number = sc.clo_number
		left join `tabStudent` st on st.name = r.student
		where {" and ".join(conditions)}
		order by p.academic_year, p.semester, p.course, sc.clo_number
		""",
		{"curriculum": curriculum, "student": student, "academic_year": academic_year},
		as_dict=True,
	)


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not f.curriculum:
		return [], []
	year_for_rules = f.academic_year or frappe.db.get_value("Academic Year", {}, "name", order_by="name desc")
	pass_level, _rate = pass_rules(f.curriculum, year_for_rules)
	rows = _levels(f.curriculum, f.student, f.academic_year)
	return _detail(rows, pass_level) if f.student else _matrix(f.curriculum, rows, pass_level)


def _detail(rows, pass_level):
	by_pi = {}
	for r in rows:
		r.whole = to_whole_level(r.level)
		r.met = _("Yes") if r.whole >= pass_level else _("No")
		r.not_met = int(r.whole < pass_level)
		r.pi_label = pi_label(r.pi) if r.pi else ""
		if r.pi:
			by_pi.setdefault(r.pi, []).append(r.whole)
	columns = [
		{"fieldname": "academic_year", "label": _("Year"), "fieldtype": "Data", "width": 70},
		{"fieldname": "semester", "label": _("Sem."), "fieldtype": "Data", "width": 50},
		{"fieldname": "course", "label": _("Course"), "fieldtype": "Link", "options": "Course", "width": 80},
		{"fieldname": "course_name", "label": _("Course Name"), "fieldtype": "Data", "width": 220},
		{"fieldname": "clo_number", "label": _("CLO"), "fieldtype": "Int", "width": 50},
		{"fieldname": "pi_label", "label": _("PI"), "fieldtype": "Data", "width": 80},
		{"fieldname": "level", "label": _("Level"), "fieldtype": "Float", "precision": 2, "width": 70},
		{"fieldname": "whole", "label": _("Whole Level"), "fieldtype": "Int", "width": 90},
		{"fieldname": "met", "label": _("At L{0}+").format(pass_level), "fieldtype": "Data", "width": 70},
		{
			"fieldname": "score_collection",
			"label": _("Score Collection"),
			"fieldtype": "Link",
			"options": "TABEE Score Collection",
			"width": 160,
		},
	]
	met_pis = sum(1 for levels in by_pi.values() if sum(levels) / len(levels) >= pass_level)
	summary = [
		{"label": _("CLO results"), "value": len(rows), "indicator": "Blue"},
		{"label": _("PIs assessed"), "value": len(by_pi), "indicator": "Blue"},
		{"label": _("PIs at L{0}+ on average").format(pass_level), "value": met_pis, "indicator": "Green"},
	]
	return columns, rows, None, None, summary


def _matrix(curriculum, rows, pass_level):
	pis = curriculum_pis(curriculum)
	field = {
		pi.name: "pi_" + frappe.scrub(pi.number).replace(".", "_").replace("(", "").replace(")", "")
		for pi in pis
	}
	students = {}
	for r in rows:
		s = students.setdefault(
			r.student, {"student": r.student, "student_name": r.student_name, "_levels": {}}
		)
		if r.pi:
			s["_levels"].setdefault(r.pi, []).append(to_whole_level(r.level))
	out = []
	for s in sorted(students.values(), key=lambda s: s["student"]):
		levels = s.pop("_levels")
		for pi, values in levels.items():
			s[field[pi]] = math.floor(100 * sum(values) / len(values)) / 100
		s["pis_below"] = sum(1 for values in levels.values() if sum(values) / len(values) < pass_level)
		out.append(s)
	columns = [
		{
			"fieldname": "student",
			"label": _("Student"),
			"fieldtype": "Link",
			"options": "Student",
			"width": 110,
		},
		{"fieldname": "student_name", "label": _("Name"), "fieldtype": "Data", "width": 200},
		{
			"fieldname": "pis_below",
			"label": _("PIs below L{0}").format(pass_level),
			"fieldtype": "Int",
			"width": 110,
		},
		*[
			{
				"fieldname": field[pi.name],
				"label": f"PI {pi.number}",
				"fieldtype": "Float",
				"precision": 2,
				"width": 75,
			}
			for pi in pis
		],
	]
	message = _("Average whole level per PI. Pick a student for the details.")
	return columns, out, message
