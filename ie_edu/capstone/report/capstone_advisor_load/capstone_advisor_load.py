# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

"""Per advisor: capstone groups and students in the year (all curricula), against the soft limit."""

import frappe
from frappe import _

from ie_edu.capstone.utils import year_setting


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not f.academic_year:
		return [], []
	limit = year_setting(f.academic_year).advisor_soft_limit
	conditions = {"academic_year": f.academic_year, "status": ["!=", "Withdrawn"]}
	if f.semester:
		conditions["semester"] = f.semester
	groups = frappe.get_all(
		"Capstone Group", conditions, ["name", "advisor", "co_advisor", "sections_label", "curriculum"]
	)
	sizes = dict(
		frappe.db.sql(
			"""select parent, count(*) from `tabCapstone Group Member`
			where parenttype = 'Capstone Group' and status != 'Removed' and parent in %s group by parent""",
			(tuple(g.name for g in groups) or ("",),),
		)
	)
	by_advisor: dict[str, frappe._dict] = {}
	for g in groups:
		for field in ("advisor", "co_advisor"):
			code = g.get(field)
			if not code:
				continue
			row = by_advisor.setdefault(
				code, frappe._dict(advisor=code, groups=0, students=0, co_advised=0, sections=[])
			)
			if field == "advisor":
				row.groups += 1
				row.students += sizes.get(g.name, 0)
				row.sections.append(f"{g.sections_label} ({g.curriculum})")
			else:
				row.co_advised += 1
	names = dict(frappe.get_all("IE Faculty", ["name", "full_name_th"], as_list=True))
	data = []
	for code in sorted(by_advisor):
		row = by_advisor[code]
		row.update(
			advisor_name=names.get(code),
			limit=limit,
			over=int(row.groups > limit),
			sections=", ".join(sorted(row.sections)),
		)
		data.append(row)
	columns = [
		{
			"fieldname": "advisor",
			"label": _("Advisor"),
			"fieldtype": "Link",
			"options": "IE Faculty",
			"width": 80,
		},
		{"fieldname": "advisor_name", "label": _("Name"), "fieldtype": "Data", "width": 200},
		{"fieldname": "groups", "label": _("Groups"), "fieldtype": "Int", "width": 80},
		{"fieldname": "students", "label": _("Students"), "fieldtype": "Int", "width": 80},
		{"fieldname": "co_advised", "label": _("Co-advised"), "fieldtype": "Int", "width": 90},
		{"fieldname": "limit", "label": _("Soft Limit"), "fieldtype": "Int", "width": 80},
		{"fieldname": "sections", "label": _("Groups (sections)"), "fieldtype": "Data", "width": 300},
	]
	over = sum(r.over for r in data)
	summary = [
		{"label": _("Advisors"), "value": len(data), "indicator": "Blue"},
		{"label": _("Groups"), "value": len(groups), "indicator": "Blue"},
		{"label": _("Over the limit"), "value": over, "indicator": "Red" if over else "Green"},
	]
	return columns, data, None, None, summary
