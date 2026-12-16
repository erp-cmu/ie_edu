"""TABEE_1 (Course Syllabus) and TABEE_2 (Course Assessment) as Word files, filled from a course portfolio.

Templates: `tabee/word_templates/tabee_1.docx` and `tabee_2.docx`, made from the university forms with
docxtpl tags. Staff download from the portfolio; faculty from their link page.
"""

import os

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from ie_edu.academics import course_results, rubric
from ie_edu.academics.word import dec, faculty_title_en, lines, num, paras, render, send
from ie_edu.tabee.analysis import pi_label
from ie_edu.tabee.utils import pass_rules

PORTFOLIO = "TABEE Course Portfolio"
FORMS = {"1": "tabee_1.docx", "2": "tabee_2.docx"}
TEMPLATES = os.path.join(os.path.dirname(__file__), "word_templates")
# docx_fix turns these into Word's own symbols (Wingdings)
CHECKED, UNCHECKED, PO_MARK = "☑", "☐", "●"


def _both(th, en, sep="\n") -> str:
	return sep.join(t.strip() for t in (th, en) if t and t.strip())


def _clo_label(clo) -> str:
	return f"CLO{clo.clo_number}" + (f" ({pi_label(clo.pi)})" if clo.pi else "")


def _common(doc) -> dict:
	course = frappe.get_doc("Course", doc.course)
	credits = str(course.credits or "")
	if course.credit_hours:
		credits = f"{credits} ({course.credit_hours})".strip()
	return {
		"course": course,
		"course_code": doc.course,
		"course_name": course.course_name_en or course.course_name_th or doc.course_name or "",
		"credits": credits,
		"semester": doc.semester,
		"year": doc.academic_year,
	}


def syllabus_context(doc) -> dict:
	ctx = _common(doc)
	course = ctx.pop("course")
	curriculum = frappe.db.get_value(
		"Curriculum", doc.curriculum, ["curriculum_name_th", "curriculum_name_en"], as_dict=True
	)
	pis = {
		p.name: p
		for p in frappe.get_all(
			"TABEE PI",
			{"name": ["in", [c.pi for c in doc.clos if c.pi] or [""]]},
			["name", "po", "description_th", "description_en"],
		)
	}
	pos = frappe.get_all(
		"TABEE PO",
		{"curriculum": doc.curriculum},
		["name", "number", "short_description_th", "description_th"],
		order_by="number",
	)
	schedule = [
		{
			"week": r.week or "",
			"topic": (r.topic or "") + (f" ({r.note})" if r.note else ""),
			"lecture": num(r.lecture_hours),
			"lab": num(r.lab_hours),
		}
		for r in doc.schedule
	]
	first_clo = {}
	for c in doc.clos:
		first_clo.setdefault(c.pi, c.clo_number)
	coordinator = next((r.faculty for r in doc.lecturers if r.is_coordinator), None)
	return {
		**ctx,
		"mark": {
			"type_ge": CHECKED if course.course_type == "General Education" else UNCHECKED,
			"type_spec": CHECKED if course.course_type == "Field of Specialization" else UNCHECKED,
			"type_free": CHECKED if course.course_type == "Free Elective" else UNCHECKED,
			"lecture": CHECKED if course.is_lecture else UNCHECKED,
			"lab": CHECKED if course.is_laboratory else UNCHECKED,
			"practice": CHECKED if course.is_practice else UNCHECKED,
			"coop": CHECKED if course.is_cooperative else UNCHECKED,
			"grading_af": CHECKED if (course.grading_type or "A-F") == "A-F" else UNCHECKED,
			"grading_su": CHECKED if course.grading_type == "S/U" else UNCHECKED,
			"grading_p": CHECKED if course.grading_type == "P" else UNCHECKED,
		},
		"prerequisite": lines(course.prerequisite) or "ไม่มี (None)",
		"curriculum_name": _both(curriculum.curriculum_name_en, curriculum.curriculum_name_th, " / ")
		if curriculum
		else doc.curriculum,
		"po_mark": PO_MARK,
		"lecturers": [faculty_title_en(r.faculty) for r in doc.lecturers],
		"coordinator": faculty_title_en(coordinator) if coordinator else "",
		"venues": paras(doc.venues),
		"references_main": paras(doc.references_main),
		"references_recommended": paras(doc.references_recommended),
		"description": paras(course.description_th, course.description_en),
		"clos": [
			{
				"label": _clo_label(c),
				"text": lines(_both(c.clo_th, c.clo_en)),
				"pos": {pis[c.pi].po} if c.pi in pis else set(),
			}
			for c in doc.clos
		],
		"pis": [
			{"label": pi_label(name), "text": _both(p.description_th, p.description_en, " / ")}
			for name, p in sorted(pis.items(), key=lambda kv: first_clo[kv[0]])
		],
		"schedule": schedule,
		"total_lecture": num(sum(r.lecture_hours or 0 for r in doc.schedule)),
		"total_lab": num(sum(r.lab_hours or 0 for r in doc.schedule)),
		"pos": [
			{
				"name": po.name,
				"label": f"PO{po.number}",
				"text": po.description_th
				if (po.short_description_th or "") in (po.description_th or "")
				else _both(po.short_description_th, po.description_th, " "),
			}
			for po in pos
		],
		"plan": [
			{
				"clos": ", ".join(n.strip() for n in (r.clo_numbers or "").split(",") if n.strip()),
				"tool": (r.assessment_tool or "") + (f" ({r.note})" if r.note else ""),
				"percent": f"{num(r.percentage)}%",
			}
			for r in doc.assessment_plan
		],
		"grading_policy": paras(doc.grading_policy),
	}


def results_context(doc) -> dict:
	ctx = _common(doc)
	course = ctx.pop("course")
	pass_level, pass_rate = pass_rules(doc.curriculum, doc.academic_year)
	rubrics = {r.clo_number: r for r in doc.rubric}
	results = {r.clo_number: r for r in doc.clo_results}
	empty = frappe._dict()
	clos = []
	for c in doc.clos:
		rb = rubrics.get(c.clo_number)
		res = results.get(c.clo_number) or empty
		clos.append(
			{
				"cell": lines(f"{_clo_label(c)}\n{_both(c.clo_th, c.clo_en)}"),
				"levels": [
					lines(_both(rb.get(f"level_{i}_th"), rb.get(f"level_{i}_en"))) if rb else ""
					for i in rubric.LEVELS
				],
				"number_label": f"{c.clo_number}" + (f" ({pi_label(c.pi)})" if c.pi else ""),
				"tool": res.assessment_tool or "",
				"item": res.assessment_item or "",
				"counts": [res.get(f"count_{i}") or 0 for i in range(5)],
				"average": dec(res.average),
				"percent": f"{dec(res.percent_pass)}%" if res.percent_pass is not None and res.total else "",
			}
		)
	dist = frappe.parse_json(doc.grade_distribution) if doc.grade_distribution else None
	if dist:
		for row in [*dist["sections"], dist["overall"]]:
			row["average"] = dec(row.get("average"))
	else:
		dist = {"grades": [], "sections": [], "overall": {"counts": {}, "total": "", "average": ""}}
	floors = course_results.floor_text(doc.grade_floors, course.grading_type)
	return {
		**ctx,
		"clos": clos,
		"notes": [
			{"number": r.clo_number, "note": lines(r.level_note)} for r in doc.clo_results if r.level_note
		],
		"pass_level": num(pass_level),
		"pass_rate": num(pass_rate),
		"discussions": [
			{"number": c.clo_number, "text": lines((results.get(c.clo_number) or empty).discussion) or "-"}
			for c in doc.clos
		],
		"dist": dist,
		"floors": [{"grade": g, "range": r} for g, r in floors],
		"stats": {
			"count": doc.students_graded or 0,
			"mean": dec(doc.total_mean),
			"sd": dec(doc.total_sd),
			"min": dec(doc.total_min),
			"max": dec(doc.total_max),
		},
		"course_discussion": paras(doc.course_discussion) or ["-"],
	}


def build(doc, form: str) -> tuple[bytes, str]:
	"""The filled form and its file name, for example TABEE_1_255230_BA-IEL-2023_2569_1.docx."""
	if form not in FORMS:
		frappe.throw(_("Unknown form {0}.").format(form))
	context = syllabus_context(doc) if form == "1" else results_context(doc)
	content = render(os.path.join(TEMPLATES, FORMS[form]), context)
	name = f"TABEE_{form}_{doc.course}_{doc.curriculum}_{doc.academic_year}_{doc.semester}.docx"
	return content, name


@frappe.whitelist()
def download(portfolio: str, form: str):
	"""Staff and lecturers who can open the portfolio: TABEE_1 (form 1) or TABEE_2 (form 2)."""
	doc = frappe.get_doc(PORTFOLIO, portfolio)
	doc.check_permission("read")
	send(*build(doc, str(form)))


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=30, seconds=60)
def download_form(token: str, form: str):
	"""From a faculty link: the syllabus link gives TABEE_1, the results link both forms."""
	from ie_edu.tabee.faculty import _open

	_link, doc, stage, _lecturer = _open(token)
	form = str(form)
	if stage == "Syllabus" and form != "1":
		frappe.throw(_("This link gives the syllabus form only."), frappe.PermissionError)
	send(*build(doc, form))
