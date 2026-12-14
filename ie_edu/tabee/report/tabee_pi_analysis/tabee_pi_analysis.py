# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

"""Per PI: the direct value under a chosen method (or all methods), the CLOs and courses behind it, and
how its course mapping changed from the previous year. Uses portfolios with submitted results.
Indirect values come from submitted Indirect Assessments (converted to 0-4); the overall average weighs
direct and indirect with the year's policy."""

import frappe
from frappe import _

from ie_edu.tabee.analysis import (
	METHODS,
	clo_results,
	course_labels,
	curriculum_pis,
	indirect_values,
	overall_average,
	pi_values,
	policy_rules,
	portfolio_mapping,
	previous_year,
	with_summary,
)
from ie_edu.tabee.utils import get_policy

ALL = "All methods"


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not (f.curriculum and f.academic_year):
		return [], []
	rules = policy_rules(f.curriculum, f.academic_year)
	methods = METHODS if f.method == ALL else (f.method or rules.method,)
	rows = with_summary(clo_results(f.curriculum, f.academic_year), rules.pass_level, rules.pass_rate)
	values = {m: pi_values(rows, m, rules.pass_level, rules.pass_rate) for m in methods}
	indirect = indirect_values(f.curriculum, f.academic_year)
	policy = get_policy(f.curriculum, f.academic_year)

	last = previous_year(f.academic_year)
	now_map, last_map = (
		portfolio_mapping(f.curriculum, f.academic_year),
		(portfolio_mapping(f.curriculum, last) if last else {}),
	)

	def courses_of(mapping, pi):
		return {c for c, pis in mapping.items() if pi in pis}

	pis = curriculum_pis(f.curriculum)
	labels = course_labels({c for c in now_map} | {c for c in last_map})
	out = []
	for pi in pis:
		row = {
			"po": f"PO{pi.po_number}",
			"pi": pi.name,
			"pi_label": f"PI {pi.number}",
			"description": pi.description_th,
		}
		main = values[methods[0]].get(pi.name)
		if main:
			row.update(
				clos=main.clos,
				students=main.students,
				failed_clos=main.failed_clos,
				courses=", ".join(labels.get(c, c) for c in main.courses),
			)
		for m in methods:
			v = values[m].get(pi.name)
			key = frappe.scrub(m)
			if v:
				row[f"{key}_average"] = v.average
				row[f"{key}_percent"] = v.percent_pass
				row[f"{key}_result"] = _("Failed") if v.failed else _("Meets")
				row[f"{key}_failed"] = v.failed
			else:
				row[f"{key}_result"] = _("No data")
		ind = indirect.get(pi.name)
		if ind:
			row.update(
				indirect_average=ind.average,
				indirect_percent=ind.percent_pass,
				indirect_measures=", ".join(ind.measures),
			)
		row["overall_average"] = overall_average(
			main.average if main else None, ind.average if ind else None, policy
		)
		now, before = courses_of(now_map, pi.name), courses_of(last_map, pi.name)
		if last and (now or before):
			changes = [f"+{labels.get(c, c)}" for c in sorted(now - before)]
			changes += [f"-{labels.get(c, c)}" for c in sorted(before - now)]
			row["mapping_change"] = ", ".join(changes) if changes else _("No change")
		out.append(row)

	columns = [
		{"fieldname": "po", "label": _("PO"), "fieldtype": "Data", "width": 60},
		{"fieldname": "pi_label", "label": _("PI"), "fieldtype": "Data", "width": 80},
		{"fieldname": "description", "label": _("PI Description"), "fieldtype": "Data", "width": 260},
	]
	for m in methods:
		key, short = frappe.scrub(m), "" if len(methods) == 1 else f"{m}: "
		columns += [
			{
				"fieldname": f"{key}_average",
				"label": _("{0}Average").format(short),
				"fieldtype": "Float",
				"precision": 2,
				"width": 100,
			},
			{
				"fieldname": f"{key}_percent",
				"label": _("{0}% at L{1}+").format(short, rules.pass_level),
				"fieldtype": "Percent",
				"width": 110,
			},
			{
				"fieldname": f"{key}_result",
				"label": _("{0}Direct Result").format(short),
				"fieldtype": "Data",
				"width": 110,
			},
		]
	columns += [
		{"fieldname": "clos", "label": _("CLOs"), "fieldtype": "Int", "width": 60},
		{"fieldname": "failed_clos", "label": _("Failed CLOs"), "fieldtype": "Int", "width": 90},
		{"fieldname": "students", "label": _("Student Results"), "fieldtype": "Int", "width": 110},
		{"fieldname": "courses", "label": _("Courses"), "fieldtype": "Data", "width": 220},
		{
			"fieldname": "indirect_average",
			"label": _("Indirect Average"),
			"fieldtype": "Float",
			"precision": 2,
			"width": 110,
		},
		{
			"fieldname": "indirect_percent",
			"label": _("Indirect % at L{0}+").format(rules.pass_level),
			"fieldtype": "Percent",
			"width": 120,
		},
		{
			"fieldname": "indirect_measures",
			"label": _("Indirect Measures"),
			"fieldtype": "Data",
			"width": 160,
		},
		{
			"fieldname": "overall_average",
			"label": _("Overall Average ({0}/{1})").format(
				int(policy.direct_weight), int(policy.indirect_weight)
			),
			"fieldtype": "Float",
			"precision": 2,
			"width": 150,
		},
	]
	if last:
		columns.append(
			{
				"fieldname": "mapping_change",
				"label": _("Courses vs {0}").format(last),
				"fieldtype": "Data",
				"width": 220,
			}
		)

	main = values[methods[0]]
	failed = sum(v.failed for v in main.values())
	summary = [
		{
			"label": _("Method"),
			"value": methods[0] if len(methods) == 1 else ALL,
			"indicator": "Blue",
			"datatype": "Data",
		},
		{
			"label": _("PIs with data"),
			"value": f"{len(main)} / {len(pis)}",
			"indicator": "Blue",
			"datatype": "Data",
		},
		{"label": _("Failed PIs"), "value": failed, "indicator": "Red" if failed else "Green"},
	]
	summary.insert(
		2,
		{
			"label": _("PIs with indirect data"),
			"value": len(indirect),
			"indicator": "Blue",
			"datatype": "Data",
		},
	)
	message = None if rows or indirect else _("No portfolio has submitted results for this year yet.")
	return columns, out, message, None, summary
