# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

"""Which portfolios still lack scores or checked evidence, and what exactly is missing, to send round as
a reminder. Evidence is ticked by staff per level (high, mid, low); paper counts."""

import re

import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	conditions = {}
	for key in ("curriculum", "academic_year", "semester", "status"):
		if f.get(key):
			conditions[key] = f.get(key)
	if f.incomplete_only:
		conditions["is_complete"] = 0
	names = frappe.get_all("TABEE Course Portfolio", filters=conditions, pluck="name", order_by="title asc")

	rows = []
	for name in names:
		doc = frappe.get_doc("TABEE Course Portfolio", name)
		coordinator = next((r for r in doc.lecturers if r.is_coordinator), None)
		filed = set()
		for ev in doc.evidence:
			if ev.file:
				filed.update(int(n) for n in re.findall(r"\d+", ev.clo_numbers or ""))
		paper = [
			c.clo_number
			for c in doc.evidence_checks
			if c.received_as == "Paper" and c.clo_number not in filed
		]
		rows.append(
			{
				"portfolio": doc.name,
				"title": doc.title,
				"curriculum": doc.curriculum,
				"semester": doc.semester,
				"status": doc.status,
				"coordinator": coordinator.faculty_name if coordinator else "",
				"scores": doc.scores_progress,
				"evidence": doc.evidence_progress,
				"complete": doc.is_complete,
				"missing": "; ".join(doc.missing_items()),
				"paper_unscanned": ", ".join(f"CLO {n}" for n in paper),
			}
		)

	columns = [
		{"fieldname": "title", "label": _("Course"), "fieldtype": "Data", "width": 260},
		{
			"fieldname": "portfolio",
			"label": _("Portfolio"),
			"fieldtype": "Link",
			"options": "TABEE Course Portfolio",
			"width": 110,
		},
		{"fieldname": "curriculum", "label": _("Curriculum"), "fieldtype": "Data", "width": 110},
		{"fieldname": "semester", "label": _("Sem."), "fieldtype": "Data", "width": 50},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 130},
		{"fieldname": "coordinator", "label": _("Coordinator"), "fieldtype": "Data", "width": 160},
		{"fieldname": "scores", "label": _("Scores"), "fieldtype": "Data", "width": 70},
		{"fieldname": "evidence", "label": _("Evidence"), "fieldtype": "Data", "width": 80},
		{"fieldname": "complete", "label": _("Complete"), "fieldtype": "Check", "width": 80},
		{"fieldname": "missing", "label": _("Missing"), "fieldtype": "Data", "width": 320},
		{"fieldname": "paper_unscanned", "label": _("Paper, Not Scanned"), "fieldtype": "Data", "width": 140},
	]
	done = sum(1 for r in rows if r["complete"])
	summary = [
		{"label": _("Portfolios"), "value": len(rows), "indicator": "Blue"},
		{"label": _("Complete"), "value": done, "indicator": "Green"},
		{
			"label": _("Incomplete"),
			"value": len(rows) - done,
			"indicator": "Red" if len(rows) - done else "Green",
		},
	]
	return columns, rows, None, None, summary
