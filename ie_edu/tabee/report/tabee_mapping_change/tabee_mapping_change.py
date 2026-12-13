# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

"""Per course: CLO-PI pairs added, removed and kept versus the previous year, and a stability %.
Source: the portfolios (what was taught) or the committee's PI Assignment (what was planned)."""

import frappe
from frappe import _

from ie_edu.tabee.analysis import (
	assignment_mapping,
	course_labels,
	pi_label,
	portfolio_mapping,
	previous_year,
)
from ie_edu.tabee.utils import pi_sort_key


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not (f.curriculum and f.academic_year):
		return [], []
	last = previous_year(f.academic_year)
	if not last:
		return [], [], _("There is no academic year before {0}.").format(f.academic_year)
	read = assignment_mapping if f.source == "PI Assignment" else portfolio_mapping
	now, before = read(f.curriculum, f.academic_year), read(f.curriculum, last)
	labels = course_labels(set(now) | set(before))

	def names(pis):
		return ", ".join(pi_label(p) for p in sorted(pis, key=pi_sort_key))

	out, totals = [], {"added": 0, "removed": 0, "kept": 0}
	for course in sorted(set(now) | set(before)):
		a, b = now.get(course, set()), before.get(course, set())
		added, removed, kept = a - b, b - a, a & b
		union = a | b
		row = {
			"course": labels.get(course, course),
			"last_year": names(b),
			"this_year": names(a),
			"added": names(added),
			"removed": names(removed),
			"kept": len(kept),
			"stability": 100 * len(kept) / len(union) if union else None,
			"changed": int(bool(added or removed)),
		}
		totals["added"] += len(added)
		totals["removed"] += len(removed)
		totals["kept"] += len(kept)
		out.append(row)

	columns = [
		{"fieldname": "course", "label": _("Course"), "fieldtype": "Data", "width": 150},
		{"fieldname": "last_year", "label": _("PIs in {0}").format(last), "fieldtype": "Data", "width": 180},
		{
			"fieldname": "this_year",
			"label": _("PIs in {0}").format(f.academic_year),
			"fieldtype": "Data",
			"width": 180,
		},
		{"fieldname": "added", "label": _("Added"), "fieldtype": "Data", "width": 150},
		{"fieldname": "removed", "label": _("Removed"), "fieldtype": "Data", "width": 150},
		{"fieldname": "kept", "label": _("Kept"), "fieldtype": "Int", "width": 60},
		{"fieldname": "stability", "label": _("Stability"), "fieldtype": "Percent", "width": 90},
	]
	pairs = totals["kept"] + totals["added"] + totals["removed"]
	summary = [
		{"label": _("Pairs kept"), "value": totals["kept"], "indicator": "Green"},
		{"label": _("Added"), "value": totals["added"], "indicator": "Blue"},
		{
			"label": _("Removed"),
			"value": totals["removed"],
			"indicator": "Orange" if totals["removed"] else "Green",
		},
		{
			"label": _("Overall stability"),
			"value": round(100 * totals["kept"] / pairs, 1) if pairs else 0,
			"datatype": "Percent",
			"indicator": "Blue",
		},
	]
	message = None
	if not before:
		source = _("PI Assignment") if f.source == "PI Assignment" else _("portfolios")
		message = _("{0} has no {1} in {2}, so every pair counts as added.").format(
			f.curriculum, source, last
		)
	return columns, out, message, None, summary
