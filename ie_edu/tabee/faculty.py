"""Faculty form: a lecturer opens one course portfolio by link, fills the syllabus or the results, and the
coordinator submits. Guest-allowed methods check the token on every call.

An Access Link of purpose "Faculty Form" points at the portfolio; its stage is "<Syllabus|Results>|<IE
Faculty>", so each lecturer has their own link per portfolio and stage. What a link may change depends on
the stage and the portfolio's status; the portfolio's own rules apply on save as for anyone who is not
staff.
"""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, cint, now_datetime

from ie_edu.academics import course_results, rubric
from ie_edu.academics.access import DEFAULT_DAYS, create_link, get_link, open_links, reveal, thai_date
from ie_edu.tabee.analysis import pi_label
from ie_edu.tabee.utils import faculty_name, is_manager, pass_rules

PURPOSE = "Faculty Form"
PORTFOLIO = "TABEE Course Portfolio"
STAGES = ("Syllabus", "Results")
OPEN_STATUS = {"Syllabus": "Syllabus Draft", "Results": "Results Draft"}

SYLLABUS_TEXT = ("venues", "references_main", "references_recommended", "grading_policy")
RESULT_DETAIL = ("assessment_tool", "assessment_item", "level_note", "discussion")


def _open(token: str):
	link = get_link(token, PURPOSE, touch=True)
	stage, _sep, faculty = (link.stage or "").partition("|")
	if link.reference_doctype != PORTFOLIO or stage not in STAGES or not faculty:
		raise frappe.PermissionError(_("This link is not valid."))
	doc = frappe.get_doc(PORTFOLIO, link.reference_name)
	lecturer = next((r for r in doc.lecturers if r.faculty == faculty), None)
	if not lecturer:
		raise frappe.PermissionError(
			_("You are no longer a lecturer of this course. Please contact the staff.")
		)
	# the page acts as this lecturer whoever is logged in to the browser (staff may open a link too):
	# faculty rules apply and submissions are recorded as the lecturer
	doc.flags.link_lecturer = lecturer
	return link, doc, stage, lecturer


def _editable(doc, stage) -> bool:
	return doc.status == OPEN_STATUS[stage]


# Guest API ------------------------------------------------------------------------------------------


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=120, seconds=60)
def get_form(token: str) -> dict:
	_link, doc, stage, lecturer = _open(token)
	return _payload(doc, stage, lecturer)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=60, seconds=60)
def save_form(token: str, data: dict | str) -> dict:
	"""Save what this stage may change. Returns the form again (names, grades and summaries filled in)."""
	_link, doc, stage, lecturer = _open(token)
	if not _editable(doc, stage):
		frappe.throw(_("This form is {0}; it can no longer be changed.").format(doc.status))
	data = frappe.parse_json(data) if isinstance(data, str) else data
	if stage == "Syllabus":
		_apply_syllabus(doc, data)
	else:
		_apply_results(doc, data)
	doc.flags.ignore_permissions = True
	doc.save()
	return _payload(doc, stage, lecturer)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60)
def submit_form(token: str) -> dict:
	"""The coordinator submits the stage, with the portfolio's checks."""
	_link, doc, stage, lecturer = _open(token)
	if not lecturer.is_coordinator:
		frappe.throw(_("Only the course coordinator can submit."), frappe.PermissionError)
	if not _editable(doc, stage):
		frappe.throw(_("This form is {0}.").format(doc.status))
	doc.flags.link_coordinator = True
	if stage == "Syllabus":
		doc.submit_syllabus()
	else:
		doc.submit_results()
	doc.reload()
	doc.add_comment(
		"Info", _("{0} submitted by {1} with the faculty form").format(stage, lecturer.faculty_name)
	)
	return _payload(doc, stage, lecturer)


def _rows(items, fields) -> list[dict]:
	return [{f: item.get(f) for f in fields} for item in (items or []) if isinstance(item, dict)]


def _grade_rows(items) -> list[dict]:
	"""Grade rows from the page. "W" typed as the total means withdrawn: no total, grade W."""
	rows = _rows(items, ("student", "section", "total", "grade"))
	for i, row in enumerate(rows, start=1):
		if str(row["total"] or "").strip().upper() != "W":
			continue
		grade = str(row["grade"] or "").strip().upper()
		if grade not in ("", "W"):
			frappe.throw(
				_("Grades row {0} ({1}): the total is W but the grade is {2}.").format(
					i, row["student"] or "-", grade
				)
			)
		row.update(total=None, grade="W")
	return rows


def _apply_syllabus(doc, data):
	# the plan uses the page's CLO numbers; set_faculty_clos then moves it with the CLOs
	doc.set(
		"assessment_plan",
		_rows(data.get("assessment_plan"), ("assessment_tool", "percentage", "clo_numbers", "note")),
	)
	if "clos" in data:
		doc.set_faculty_clos(_rows(data.get("clos"), ("clo_number", "new", "clo_th", "clo_en")))
	for field in SYLLABUS_TEXT:
		if field in data:
			doc.set(field, data.get(field))
	doc.set(
		"schedule",
		_rows(data.get("schedule"), ("week", "topic", "lecture_hours", "lab_hours", "note")),
	)


def _apply_results(doc, data):
	if "course_discussion" in data:
		doc.course_discussion = data.get("course_discussion")
	doc.set("grade_floors", _rows(data.get("grade_floors"), ("grade", "min_total")))
	doc.set("grades", _grade_rows(data.get("grades")))
	levels = []
	for r in data.get("clo_levels") or []:
		# the page keys levels by CLO number; a key that is not a number is kept for the checks
		values = {(cint(k) if str(k).isdigit() else str(k)): v for k, v in (r.get("levels") or {}).items()}
		levels.append(
			{
				"student": r.get("student"),
				"section": r.get("section"),
				"outcome_levels": course_results.write_levels(values),
			}
		)
	doc.set("clo_levels", levels)
	rubrics = {cint(r.get("clo_number")): r for r in data.get("rubric") or []}
	existing = {r.clo_number: r for r in doc.rubric}
	for clo in doc.clos:
		r = rubrics.get(clo.clo_number)
		if r is None:
			continue
		row = existing.get(clo.clo_number) or doc.append("rubric", {"clo_number": clo.clo_number})
		row.update({f: (r.get(f) or None) for f in rubric.FIELDS})
	# typed counts are taken only for CLOs without pasted levels (the save recounts those)
	pasted = {
		n for r in levels for n in course_results.read_levels(r["outcome_levels"]) if isinstance(n, int)
	}
	details = {cint(r.get("clo_number")): r for r in data.get("clo_results") or []}
	rows = {r.clo_number: r for r in doc.clo_results}
	for clo in doc.clos:
		d = details.get(clo.clo_number)
		if d is None:
			continue
		row = rows.get(clo.clo_number) or doc.append("clo_results", {"clo_number": clo.clo_number})
		row.update({f: d.get(f) for f in RESULT_DETAIL})
		if clo.clo_number not in pasted and not doc.is_capstone() and d.get("counts") is not None:
			counts = list(d.get("counts") or [])[:5] + [0] * 5
			row.source = "Manual"
			for i in range(5):
				row.set(f"count_{i}", max(cint(counts[i]), 0))


# What the page shows --------------------------------------------------------------------------------


def _payload(doc, stage, lecturer) -> dict:
	course = frappe.db.get_value(
		"Course",
		doc.course,
		[
			"name",
			"abbreviation",
			"course_name_th",
			"course_name_en",
			"credits",
			"credit_hours",
			"course_type",
			"grading_type",
			"is_lecture",
			"is_laboratory",
			"is_practice",
			"is_cooperative",
			"prerequisite",
			"description_th",
			"description_en",
		],
		as_dict=True,
	)
	curriculum = frappe.db.get_value(
		"Curriculum", doc.curriculum, ["name", "curriculum_name_th", "curriculum_name_en"], as_dict=True
	)
	pis = {
		p.name: p
		for p in frappe.get_all(
			"TABEE PI",
			{"name": ["in", [c.pi for c in doc.clos if c.pi] or [""]]},
			["name", "po", "description_th", "description_en"],
		)
	}
	pass_level, pass_rate = pass_rules(doc.curriculum, doc.academic_year)
	editable = _editable(doc, stage)
	problems, warnings = [], []
	if editable and stage == "Syllabus":
		problems = doc.syllabus_problems()
	elif editable:
		problems, warnings = doc.results_blocking(), doc.results_warnings()
	pasted = doc.pasted_clos() if stage == "Results" else set()
	return {
		"portfolio": doc.name,
		"stage": stage,
		"status": doc.status,
		"editable": editable,
		"faculty": {"id": lecturer.faculty, "name": lecturer.faculty_name},
		"is_coordinator": bool(lecturer.is_coordinator),
		"course": course,
		"curriculum": curriculum,
		"academic_year": doc.academic_year,
		"semester": doc.semester,
		"lecturers": [
			{"faculty": r.faculty, "name": r.faculty_name, "coordinator": bool(r.is_coordinator)}
			for r in doc.lecturers
		],
		"clos": [
			{
				"clo_number": c.clo_number,
				"pi": c.pi,
				"pi_label": pi_label(c.pi) if c.pi else None,
				"po": pis[c.pi].po if c.pi in pis else None,
				"pi_th": pis[c.pi].description_th if c.pi in pis else None,
				"pi_en": pis[c.pi].description_en if c.pi in pis else None,
				"clo_th": c.clo_th,
				"clo_en": c.clo_en,
			}
			for c in doc.clos
		],
		"assessment_plan": [
			{
				"assessment_tool": r.assessment_tool,
				"percentage": r.percentage,
				"clo_numbers": r.clo_numbers,
				"note": r.note,
			}
			for r in doc.assessment_plan
		],
		"tools": frappe.get_all("Assessment Tool", pluck="name", order_by="name"),
		"pos": [
			{
				"name": po.name,
				"label": f"PO{po.number}",
				"short_th": po.short_description_th,
				"description_th": po.description_th,
				"description_en": po.description_en,
			}
			for po in frappe.get_all(
				"TABEE PO",
				{"curriculum": doc.curriculum},
				["name", "number", "short_description_th", "description_th", "description_en"],
				order_by="number",
			)
		],
		**{f: doc.get(f) for f in SYLLABUS_TEXT},
		"schedule": [
			{
				"week": r.week,
				"topic": r.topic,
				"lecture_hours": r.lecture_hours,
				"lab_hours": r.lab_hours,
				"note": r.note,
			}
			for r in doc.schedule
		],
		"grading": course_results.grade_scale(course.grading_type if course else None),
		"grade_floors": [{"grade": f.grade, "min_total": f.min_total} for f in doc.grade_floors],
		"grades": [
			{
				"student": r.student,
				"student_name": r.student_name,
				"section": r.section,
				# a blank total is stored as 0; without a grade from it, show it blank again
				"total": r.total or (None if r.grade in (None, "", *course_results.NOT_GRADED) else 0),
				"grade": r.grade,
				"non_ie": bool(r.non_ie),
				"other_curriculum": bool(r.other_curriculum),
			}
			for r in doc.grades
		],
		"clo_levels": [
			{
				"student": r.student,
				"student_name": r.student_name,
				"section": r.section,
				"non_ie": bool(r.non_ie),
				"other_curriculum": bool(r.other_curriculum),
				"levels": {str(n): v for n, v in course_results.read_levels(r.outcome_levels).items()},
			}
			for r in doc.clo_levels
		],
		"rubric": [{"clo_number": r.clo_number, **rubric.values(r)} for r in doc.rubric],
		"clo_results": [
			{
				"clo_number": r.clo_number,
				**{f: r.get(f) for f in RESULT_DETAIL},
				"counts": [r.get(f"count_{i}") or 0 for i in range(5)],
				"pasted": r.clo_number in pasted,
				"total": r.total or 0,
				"average": r.average,
				"percent_pass": r.percent_pass,
				"passed": bool(r.passed),
			}
			for r in doc.clo_results
		],
		"capstone": doc.is_capstone(),
		"course_discussion": doc.course_discussion,
		"pass_level": pass_level,
		"pass_rate": pass_rate,
		"distribution": frappe.parse_json(doc.grade_distribution) if doc.grade_distribution else None,
		"stats": {
			"count": doc.students_graded,
			"mean": doc.total_mean,
			"sd": doc.total_sd,
			"min": doc.total_min,
			"max": doc.total_max,
		},
		"problems": problems,
		"warnings": warnings,
	}


# Staff ----------------------------------------------------------------------------------------------


def _email(faculty: str) -> str | None:
	return frappe.db.get_value("IE Faculty", faculty, "primary_email")


class _Course:
	"""Labels used in the link rows and messages of one portfolio."""

	def __init__(self, doc):
		self.doc = doc
		self.label = f"{doc.course} {doc.course_name or ''}".strip()
		course_th = frappe.db.get_value("Course", doc.course, "course_name_th")
		self.label_th = f"{doc.course} {course_th or doc.course_name or ''}".strip()

	def row(self, r, stage: str, url: str | None, expires_on, email: str | None, emailed=False) -> dict:
		doc = self.doc
		person = r.faculty_name or faculty_name(r.faculty)
		name_th = frappe.db.get_value("IE Faculty", r.faculty, "full_name_th")
		stage_th = "แผนการสอน" if stage == "Syllabus" else "ผลการประเมิน"
		expires = thai_date(expires_on) if expires_on else ""
		return {
			"faculty": r.faculty,
			"faculty_name": person,
			"coordinator": "Yes" if r.is_coordinator else "",
			"course": self.label,
			"stage": stage,
			"expires": expires,
			"email": email,
			"emailed": emailed,
			"link": url,
			"message": url
			and (
				f"เรียน {name_th or person} ขอความกรุณากรอก{stage_th} กระบวนวิชา {self.label_th} "
				f"ภาคการศึกษาที่ {doc.semester}/{doc.academic_year} ได้ที่ลิงก์ {url} "
				f"(ใช้ได้ถึงวันที่ {expires})"
			),
		}


@frappe.whitelist()
def send_links(portfolio: str, stage: str, days: int = DEFAULT_DAYS, email: int = 0) -> list[dict]:
	"""One link per lecturer of the portfolio for this stage; their earlier link for it is revoked.
	Anyone who can open the portfolio can show the links again later (`get_links`)."""
	if not is_manager():
		frappe.throw(_("Only staff can send faculty links."), frappe.PermissionError)
	if stage not in STAGES:
		frappe.throw(_("Unknown stage {0}.").format(stage))
	doc = frappe.get_doc(PORTFOLIO, portfolio)
	if not doc.lecturers:
		frappe.throw(_("Add the lecturers first."))
	course = _Course(doc)
	expires_on = add_days(now_datetime(), cint(days))
	out, email_ready = [], None
	for r in doc.lecturers:
		key = f"{stage}|{r.faculty}"
		for name in frappe.get_all(
			"Access Link",
			{"reference_doctype": PORTFOLIO, "reference_name": doc.name, "stage": key, "revoked": 0},
			pluck="name",
		):
			frappe.db.set_value("Access Link", name, "revoked", 1, update_modified=False)
		person = r.faculty_name or faculty_name(r.faculty)
		address = _email(r.faculty)
		url = create_link(
			PURPOSE,
			PORTFOLIO,
			doc.name,
			user=r.user,
			email=address,
			recipient_name=person,
			stage=key,
			days=cint(days),
		)
		emailed = False
		if cint(email) and address and email_ready is not False:
			try:
				frappe.sendmail(
					recipients=[address],
					subject=_("{0}: {1} form").format(course.label, stage),
					message=_(
						"<p>Dear {0},</p><p>Please fill in the {1} form of {2}:</p>"
						'<p><a href="{3}">{3}</a></p><p>The link expires in {4} days.</p>'
					).format(
						frappe.utils.escape_html(person or ""), stage.lower(), course.label, url, cint(days)
					),
				)
				emailed = email_ready = True
			except frappe.OutgoingEmailError:
				frappe.clear_last_message()
				email_ready = False
		out.append(course.row(r, stage, url, expires_on, address, emailed))
	if email_ready is False:
		frappe.msgprint(
			_("No outgoing email account is set up, so no email was sent. Hand out the links instead."),
			indicator="orange",
		)
	return out


@frappe.whitelist()
def get_links(portfolio: str, stage: str) -> list[dict]:
	"""The lecturers' links of this stage that still work, for anyone who can open the portfolio.
	Each link shown is logged on its Access Link."""
	if stage not in STAGES:
		frappe.throw(_("Unknown stage {0}.").format(stage))
	doc = frappe.get_doc(PORTFOLIO, portfolio)
	doc.check_permission("read")
	course = _Course(doc)
	links = {}
	for link in open_links({"reference_doctype": PORTFOLIO, "reference_name": doc.name}):
		links.setdefault(link.stage, link)  # newest first
	out = []
	for r in doc.lecturers:
		if link := links.get(f"{stage}|{r.faculty}"):
			out.append(course.row(r, stage, reveal(link), link.expires_on, link.email))
	return out
