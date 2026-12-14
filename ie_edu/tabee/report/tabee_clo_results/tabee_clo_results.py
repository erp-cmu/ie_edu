# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

"""Per portfolio CLO: counts at each level, average, % at the pass level, and whether it meets the
year's pass rate. Shows every portfolio status unless "Submitted results only" is ticked."""

import frappe
from frappe import _

from ie_edu.tabee.analysis import RESULT_STATES, clo_results, pi_label, with_summary
from ie_edu.tabee.utils import pass_rules


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not (f.curriculum and f.academic_year):
		return [], []
	pass_level, pass_rate = pass_rules(f.curriculum, f.academic_year)
	rows = clo_results(
		f.curriculum,
		f.academic_year,
		states=RESULT_STATES if f.submitted_only else None,
		course=f.course,
		semester=f.semester,
	)
	with_summary(rows, pass_level, pass_rate)
	for row in rows:
		row.pi_label = pi_label(row.pi) if row.pi else ""
		row.result = _("No result") if not row.total else (_("Meets") if row.passed else _("Below pass rate"))
		row.below = int(bool(row.total) and not row.passed)

	columns = [
		{
			"fieldname": "portfolio",
			"label": _("Portfolio"),
			"fieldtype": "Link",
			"options": "TABEE Course Portfolio",
			"width": 120,
		},
		{"fieldname": "course", "label": _("Course"), "fieldtype": "Link", "options": "Course", "width": 80},
		{"fieldname": "course_name", "label": _("Course Name"), "fieldtype": "Data", "width": 200},
		{"fieldname": "semester", "label": _("Sem."), "fieldtype": "Data", "width": 50},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 130},
		{"fieldname": "clo_number", "label": _("CLO"), "fieldtype": "Int", "width": 50},
		{"fieldname": "pi_label", "label": _("PI"), "fieldtype": "Data", "width": 80},
		{"fieldname": "source", "label": _("Source"), "fieldtype": "Data", "width": 110},
		{"fieldname": "assessment_tool", "label": _("Exam / Assignment"), "fieldtype": "Data", "width": 130},
		{"fieldname": "assessment_item", "label": _("Question No."), "fieldtype": "Data", "width": 90},
		*[
			{"fieldname": f"count_{i}", "label": _("L{0}").format(i), "fieldtype": "Int", "width": 50}
			for i in range(5)
		],
		{"fieldname": "total", "label": _("Students"), "fieldtype": "Int", "width": 80},
		{"fieldname": "average", "label": _("Average"), "fieldtype": "Float", "precision": 2, "width": 80},
		{
			"fieldname": "percent_pass",
			"label": _("% at L{0}+").format(pass_level),
			"fieldtype": "Percent",
			"width": 90,
		},
		{"fieldname": "result", "label": _("Result"), "fieldtype": "Data", "width": 120},
		{"fieldname": "discussion", "label": _("Discussion"), "fieldtype": "Data", "width": 250},
	]
	with_result = [r for r in rows if r.total]
	below = sum(r.below for r in rows)
	summary = [
		{"label": _("CLOs"), "value": len(rows), "indicator": "Blue"},
		{"label": _("With results"), "value": len(with_result), "indicator": "Blue"},
		{
			"label": _("Below pass rate ({0}%)").format(pass_rate),
			"value": below,
			"indicator": "Red" if below else "Green",
		},
	]
	return columns, rows, None, None, summary
