# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

"""Per PI: the default-method direct value for the year, whether it is deficient, and the trend over
past years (each year judged by its own policy), with the indirect and overall averages for the year."""

import frappe
from frappe import _

from ie_edu.tabee.analysis import (
	clo_results,
	curriculum_pis,
	indirect_values,
	overall_average,
	pi_values,
	policy_rules,
	with_summary,
	years_back,
)
from ie_edu.tabee.utils import get_policy


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not (f.curriculum and f.academic_year):
		return [], []
	rules = policy_rules(f.curriculum, f.academic_year)
	years = years_back(f.academic_year, int(f.years or 4))

	by_year = {}
	for year in years:
		policy = get_policy(f.curriculum, year, required=False)
		if not policy:
			continue
		rows = with_summary(clo_results(f.curriculum, year), policy.pass_level, policy.pass_rate)
		by_year[year] = pi_values(rows, policy.default_pi_method, policy.pass_level, policy.pass_rate)

	current = by_year.get(f.academic_year, {})
	indirect = indirect_values(f.curriculum, f.academic_year)
	policy = get_policy(f.curriculum, f.academic_year)
	out, deficient = [], 0
	for pi in curriculum_pis(f.curriculum):
		v = current.get(pi.name)
		row = {"po": f"PO{pi.po_number}", "pi": f"PI {pi.number}", "description": pi.description_th}
		if v:
			row.update(average=v.average, percent=v.percent_pass, failed=v.failed)
			row["result"] = _("Deficient") if v.failed else _("Meets")
			deficient += v.failed
		else:
			row["result"] = _("No data")
		ind = indirect.get(pi.name)
		row["indirect"] = ind.average if ind else None
		row["overall"] = overall_average(v.average if v else None, row["indirect"], policy)
		for year in years:
			past = by_year.get(year, {}).get(pi.name)
			row[f"y{year}"] = past.percent_pass if past else None
		out.append(row)

	columns = [
		{"fieldname": "po", "label": _("PO"), "fieldtype": "Data", "width": 60},
		{"fieldname": "pi", "label": _("PI"), "fieldtype": "Data", "width": 80},
		{"fieldname": "description", "label": _("PI Description"), "fieldtype": "Data", "width": 300},
		{"fieldname": "average", "label": _("Average"), "fieldtype": "Float", "precision": 2, "width": 80},
		{
			"fieldname": "percent",
			"label": _("% at L{0}+").format(rules.pass_level),
			"fieldtype": "Percent",
			"width": 90,
		},
		{"fieldname": "result", "label": _("Result"), "fieldtype": "Data", "width": 100},
		{
			"fieldname": "indirect",
			"label": _("Indirect Avg"),
			"fieldtype": "Float",
			"precision": 2,
			"width": 90,
		},
		{
			"fieldname": "overall",
			"label": _("Overall Avg"),
			"fieldtype": "Float",
			"precision": 2,
			"width": 90,
		},
		*[
			{"fieldname": f"y{y}", "label": _("{0} %").format(y), "fieldtype": "Percent", "width": 80}
			for y in years
		],
	]
	with_data = [r for r in out if r.get("percent") is not None]
	chart = (
		{
			"data": {
				"labels": [r["pi"] for r in with_data],
				"datasets": [
					{
						"name": _("% at L{0}+").format(rules.pass_level),
						"values": [r["percent"] for r in with_data],
					},
					{
						"name": _("Pass rate"),
						"values": [rules.pass_rate] * len(with_data),
						"chartType": "line",
					},
				],
			},
			"type": "axis-mixed",
			"colors": ["#4f8fd6", "#e05252"],
			"axisOptions": {"xIsSeries": 0},
		}
		if with_data
		else None
	)
	summary = [
		{"label": _("Method"), "value": rules.method, "indicator": "Blue", "datatype": "Data"},
		{"label": _("PIs with data"), "value": len(with_data), "indicator": "Blue"},
		{"label": _("Deficient"), "value": deficient, "indicator": "Red" if deficient else "Green"},
	]
	return columns, out, None, chart, summary
