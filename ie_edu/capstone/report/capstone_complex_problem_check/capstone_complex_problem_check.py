# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

"""For inspectors, in the TABEE layout: criteria 1-7 as rows, one column per project; each cell is the
number of submitted reviews marking the criterion met (for example 2/3), then reviews passed and the
project result."""

import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not (f.curriculum and f.academic_year):
		return [], []
	conditions = {"curriculum": f.curriculum, "academic_year": f.academic_year, "status": ["!=", "Withdrawn"]}
	if f.semester:
		conditions["semester"] = f.semester
	groups = frappe.get_all(
		"Capstone Group",
		conditions,
		["name", "sections_label", "project_title", "complexity_result"],
		order_by="sections_label",
	)
	criteria = frappe.get_all(
		"TABEE Complexity Criterion", {"active": 1}, ["name", "number", "description_th"], order_by="number"
	)
	reviews = frappe.get_all(
		"Capstone Complexity Review",
		{"group": ["in", [g.name for g in groups] or [""]], "status": "Submitted"},
		["name", "group", "result"],
	)
	items = frappe.get_all(
		"Capstone Complexity Review Item",
		{
			"parent": ["in", [r.name for r in reviews] or [""]],
			"parenttype": "Capstone Complexity Review",
			"meets": 1,
		},
		["parent", "criterion"],
	)
	review_group = {r.name: r.group for r in reviews}
	met: dict[tuple[str, str], int] = {}
	for i in items:
		key = (review_group[i.parent], i.criterion)
		met[key] = met.get(key, 0) + 1
	count = {g.name: sum(1 for r in reviews if r.group == g.name) for g in groups}

	columns = [{"fieldname": "criterion", "label": _("Characteristic"), "fieldtype": "Data", "width": 420}]
	for i, g in enumerate(groups, 1):
		columns.append(
			{
				"fieldname": f"g{i}",
				"label": f"#{i} {g.sections_label}",
				"fieldtype": "Data",
				"width": 110,
			}
		)
	data = []
	for c in criteria:
		row = {"criterion": f"{c.number}. {c.description_th}"}
		for i, g in enumerate(groups, 1):
			row[f"g{i}"] = f"{met.get((g.name, c.name), 0)}/{count[g.name]}" if count[g.name] else ""
		data.append(row)
	passed = {"criterion": _("Reviews passed"), "bold": 1}
	result = {"criterion": _("Project result"), "bold": 1}
	title = {"criterion": _("Project")}
	for i, g in enumerate(groups, 1):
		passes = sum(1 for r in reviews if r.group == g.name and r.result == "Pass")
		passed[f"g{i}"] = f"{passes}/{count[g.name]}" if count[g.name] else ""
		result[f"g{i}"] = _(g.complexity_result) if g.complexity_result else _("No review")
		title[f"g{i}"] = g.project_title
	data += [passed, result, title]
	message = _(
		"Each cell: reviews marking the characteristic met / submitted reviews. A review passes with criterion 1 and at least 3 of 2-7."
	)
	return columns, data, message
