"""Shared calculations for the TABEE reports. PI values are never stored: they are computed here from
portfolio CLO results, so a method can be added or changed without re-entering data."""

import frappe
from frappe import _

from ie_edu.tabee.utils import get_policy, pi_sort_key, summarize_counts

METHODS = ("Pooled", "Average of CLOs", "Weakest CLO")
RESULT_STATES = ("Results Submitted", "Approved")


def previous_year(academic_year: str) -> str | None:
	"""The academic year before this one, if it exists (years are named by their Thai year)."""
	try:
		name = str(int(academic_year) - 1)
	except TypeError, ValueError:
		return None
	return name if frappe.db.exists("Academic Year", name) else None


def years_back(academic_year: str, count: int) -> list[str]:
	"""This year and up to `count - 1` earlier ones that exist, oldest first."""
	years, year = [], academic_year
	while year and len(years) < count:
		years.append(year)
		year = previous_year(year)
	return list(reversed(years))


def policy_rules(curriculum: str, academic_year: str) -> frappe._dict:
	"""The year's pass level, pass rate and default method. Stops the report with a message when the
	policy is missing, as the plan requires."""
	policy = get_policy(curriculum, academic_year)
	return frappe._dict(
		pass_level=policy.pass_level, pass_rate=policy.pass_rate, method=policy.default_pi_method
	)


def clo_results(
	curriculum: str,
	academic_year: str,
	*,
	states: tuple | None = RESULT_STATES,
	course: str | None = None,
	semester: str | None = None,
) -> list[frappe._dict]:
	"""One row per portfolio CLO, with its result when there is one."""
	conditions = ["p.curriculum = %(curriculum)s", "p.academic_year = %(academic_year)s"]
	if states:
		conditions.append("p.status in %(states)s")
	if course:
		conditions.append("p.course = %(course)s")
	if semester:
		conditions.append("p.semester = %(semester)s")
	return frappe.db.sql(
		f"""
		select p.name as portfolio, p.course, p.course_name, p.semester, p.status,
			c.clo_number, c.pi, coalesce(c.clo_th, c.clo_en) as clo,
			r.source, r.score_collection, r.discussion, r.assessment_tool, r.assessment_item,
			coalesce(r.count_0, 0) as count_0, coalesce(r.count_1, 0) as count_1,
			coalesce(r.count_2, 0) as count_2, coalesce(r.count_3, 0) as count_3,
			coalesce(r.count_4, 0) as count_4
		from `tabTABEE Course Portfolio` p
		join `tabTABEE Course Portfolio CLO` c
			on c.parent = p.name and c.parenttype = 'TABEE Course Portfolio'
		left join `tabTABEE Course Portfolio CLO Result` r
			on r.parent = p.name and r.parenttype = 'TABEE Course Portfolio' and r.clo_number = c.clo_number
		where {" and ".join(conditions)}
		order by p.course, p.semester, c.clo_number
		""",
		{
			"curriculum": curriculum,
			"academic_year": academic_year,
			"states": states,
			"course": course,
			"semester": semester,
		},
		as_dict=True,
	)


def counts_of(row) -> list[int]:
	return [int(row.get(f"count_{i}") or 0) for i in range(5)]


def with_summary(rows, pass_level: int, pass_rate: float) -> list[frappe._dict]:
	"""Recompute total, average, % at pass level and pass/fail with the given year's rules."""
	for row in rows:
		row.update(summarize_counts(counts_of(row), pass_level, pass_rate))
	return rows


def pi_values(rows, method: str, pass_level: int, pass_rate: float) -> dict[str, frappe._dict]:
	"""Direct value per PI under one method. Only CLOs with a PI and at least one student count."""
	by_pi: dict[str, list] = {}
	for row in rows:
		if row.pi and row.total:
			by_pi.setdefault(row.pi, []).append(row)

	values = {}
	for pi, clos in by_pi.items():
		if method == "Pooled":
			pooled = [sum(c[i] for c in map(counts_of, clos)) for i in range(5)]
			summary = summarize_counts(pooled, pass_level, pass_rate)
			average, percent = summary["average"], summary["percent_pass"]
		elif method == "Average of CLOs":
			average = sum(c.average for c in clos) / len(clos)
			percent = sum(c.percent_pass for c in clos) / len(clos)
		elif method == "Weakest CLO":
			weakest = min(clos, key=lambda c: (c.percent_pass, c.average))
			average, percent = weakest.average, weakest.percent_pass
		else:
			frappe.throw(_("Unknown PI method {0}.").format(method))
		values[pi] = frappe._dict(
			average=round(average, 4),
			percent_pass=round(percent, 4),
			failed=int(percent < pass_rate),
			clos=len(clos),
			failed_clos=sum(1 for c in clos if not c.passed),
			students=sum(c.total for c in clos),
			courses=sorted({c.course for c in clos}),
		)
	return values


def curriculum_pis(curriculum: str) -> list[frappe._dict]:
	pis = frappe.get_all(
		"TABEE PI", {"curriculum": curriculum}, ["name", "number", "po", "tk", "description_th"]
	)
	po_numbers = dict(
		frappe.get_all("TABEE PO", {"curriculum": curriculum}, ["name", "number"], as_list=True)
	)
	for pi in pis:
		pi.po_number = po_numbers.get(pi.po)
	return sorted(pis, key=lambda p: pi_sort_key(p.name))


def portfolio_mapping(curriculum: str, academic_year: str) -> dict[str, set[str]]:
	"""Course -> PIs its portfolios carry in the year (all semesters, any status)."""
	mapping: dict[str, set[str]] = {}
	for course, pi in frappe.db.sql(
		"""select p.course, c.pi from `tabTABEE Course Portfolio` p
		join `tabTABEE Course Portfolio CLO` c on c.parent = p.name and c.parenttype = 'TABEE Course Portfolio'
		where p.curriculum = %s and p.academic_year = %s and ifnull(c.pi, '') != ''""",
		(curriculum, academic_year),
	):
		mapping.setdefault(course, set()).add(pi)
	return mapping


def assignment_mapping(curriculum: str, academic_year: str) -> dict[str, set[str]]:
	"""Course -> PIs in the committee's PI Assignment for the year."""
	mapping: dict[str, set[str]] = {}
	name = frappe.db.exists("TABEE PI Assignment", {"curriculum": curriculum, "academic_year": academic_year})
	if name:
		for course, pi in frappe.get_all(
			"TABEE PI Assignment Course",
			{"parent": name, "parenttype": "TABEE PI Assignment"},
			["course", "pi"],
			as_list=True,
		):
			mapping.setdefault(course, set()).add(pi)
	return mapping


def pi_label(pi_name: str) -> str:
	return "PI " + pi_name.rsplit("PI ", 1)[-1]


def course_labels(courses) -> dict[str, str]:
	rows = frappe.get_all("Course", {"name": ["in", list(courses) or [""]]}, ["name", "abbreviation"])
	return {r.name: f"{r.name} {r.abbreviation}" if r.abbreviation else r.name for r in rows}


def indirect_values(curriculum: str, academic_year: str) -> dict[str, frappe._dict]:
	"""Indirect value per PI from the year's submitted Indirect Assessments. Each instrument's score is
	converted linearly to 0-4; a PI measured by several instruments gets their mean. The % at pass level
	is known only for in-system surveys."""
	from ie_edu.tabee.survey import to_level

	rows = frappe.db.sql(
		"""select a.measure, a.source, a.scale_min, a.scale_max, i.pi, i.score, i.percent_pass
		from `tabTABEE Indirect Assessment` a
		join `tabTABEE Indirect Assessment Item` i on i.parent = a.name and i.parenttype = 'TABEE Indirect Assessment'
		where a.curriculum = %s and a.academic_year = %s and a.docstatus = 1""",
		(curriculum, academic_year),
		as_dict=True,
	)
	by_pi: dict[str, list] = {}
	for r in rows:
		by_pi.setdefault(r.pi, []).append(r)
	values = {}
	for pi, items in by_pi.items():
		levels = [to_level(i.score, i.scale_min, i.scale_max) for i in items]
		percents = [i.percent_pass for i in items if i.source == "In-system"]
		values[pi] = frappe._dict(
			average=round(sum(levels) / len(levels), 4),
			percent_pass=round(sum(percents) / len(percents), 4) if percents else None,
			measures=sorted({i.measure for i in items}),
		)
	return values


def overall_average(direct: float | None, indirect: float | None, policy) -> float | None:
	"""Weighted mean of the direct and indirect averages (0-4) with the policy's weights. With only one
	of them, that one is the overall value."""
	if direct is None and indirect is None:
		return None
	if indirect is None:
		return direct
	if direct is None:
		return indirect
	return round((policy.direct_weight * direct + policy.indirect_weight * indirect) / 100, 4)
