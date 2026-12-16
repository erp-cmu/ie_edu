"""Indirect measures: survey invitations, the guest API behind the one-time survey link, and the
aggregation of responses into an Indirect Assessment.

The survey page itself is part of the frontend (phase 6); it calls `get_survey` and `submit_survey`."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, cint, now_datetime

from ie_edu.academics.access import (
	DEFAULT_DAYS,
	create_link,
	get_link,
	mark_used,
	open_links,
	reveal,
	revoke_links,
	thai_date,
)
from ie_edu.academics.access import _hash as hash_token
from ie_edu.tabee.utils import get_policy, is_manager, pi_sort_key

PURPOSE = "Exit Survey"
INVITATION = "TABEE Survey Invitation"


def to_level(score: float, scale_min: int, scale_max: int) -> float:
	"""Linear conversion of a score on the instrument's scale to 0-4 (policy "Linear to 0-4")."""
	if scale_max == scale_min:
		return 0.0
	return (float(score) - scale_min) / (scale_max - scale_min) * 4


def pis_for_measure(curriculum: str, academic_year: str, measure: str) -> list[str]:
	"""PIs the year's PI Assignment ticks for an indirect measure, in PI order."""
	field = {"Exit Survey": "exit_survey", "Employer Survey": "employer_survey"}[measure]
	assignment = frappe.db.exists(
		"TABEE PI Assignment", {"curriculum": curriculum, "academic_year": academic_year}
	)
	if not assignment:
		frappe.throw(_("There is no PI Assignment for {0} {1}.").format(curriculum, academic_year))
	pis = frappe.get_all(
		"TABEE PI Assignment Indirect",
		{"parent": assignment, "parenttype": "TABEE PI Assignment", field: 1},
		pluck="pi",
	)
	return sorted(pis, key=pi_sort_key)


# Invitations ---------------------------------------------------------------------------------------


def invite_students(instrument: str, academic_year: str, year_admitted: int) -> dict:
	"""Invite every active student of the instrument's curriculum admitted in `year_admitted`.
	Students already invited for the year are skipped."""
	inst = frappe.get_doc("TABEE Survey Instrument", instrument)
	if not inst.run_in_system:
		frappe.throw(_("{0} does not run in the system.").format(instrument))
	students = frappe.get_all(
		"Student",
		{"curriculum": inst.curriculum, "status": "Active", "year_admitted": cint(year_admitted)},
		pluck="name",
		order_by="name",
	)
	existing = set(
		frappe.get_all(
			INVITATION, {"instrument": instrument, "academic_year": academic_year}, pluck="student"
		)
	)
	created = 0
	for student in students:
		if student in existing:
			continue
		frappe.get_doc(
			{
				"doctype": INVITATION,
				"instrument": instrument,
				"academic_year": academic_year,
				"student": student,
			}
		).insert()
		created += 1
	return {"created": created, "skipped": len(students) - created, "students": len(students)}


@frappe.whitelist()
def send_links(invitations: list | str, days: int = DEFAULT_DAYS, email: int = 0) -> list[dict]:
	"""Create a fresh one-time link for each invitation that has no response yet, and email it when the
	student has an email address. Earlier links of the invitation are revoked. Anyone who can open an
	invitation can show its link again later (`get_links`)."""
	if not is_manager():
		frappe.throw(_("Only staff can send survey links."), frappe.PermissionError)
	names = frappe.parse_json(invitations) if isinstance(invitations, str) else invitations
	out, email_ready, titles = [], None, {}
	for name in names:
		inv = frappe.get_doc(INVITATION, name)
		if inv.status == "Responded":
			continue
		revoke_links(INVITATION, inv.name)
		url = create_link(
			PURPOSE,
			INVITATION,
			inv.name,
			email=inv.email,
			recipient_name=inv.student_name,
			days=cint(days),
			single_use=True,
		)
		emailed = False
		if cint(email) and inv.email and email_ready is not False:
			try:
				_email_link(inv, url, cint(days))
				emailed = email_ready = True
			except frappe.OutgoingEmailError:
				frappe.clear_last_message()
				email_ready = False
		inv.db_set(
			{
				"status": "Sent",
				"sent_on": now_datetime(),
				"expires_on": add_days(now_datetime(), cint(days)),
				"emailed": 1 if emailed else inv.emailed,
			}
		)
		if inv.instrument not in titles:
			titles[inv.instrument] = _survey_title(inv.instrument)
		out.append(_row(inv, titles[inv.instrument], url, add_days(now_datetime(), cint(days)), emailed))
	if email_ready is False:
		frappe.msgprint(
			_("No outgoing email account is set up, so no email was sent. Hand out the links instead."),
			indicator="orange",
		)
	return out


def _row(inv, title: str, url: str | None, expires_on, emailed=False) -> dict:
	expires = thai_date(expires_on) if expires_on else ""
	return {
		"invitation": inv.name,
		"student": inv.student,
		"student_name": inv.student_name,
		"survey": title,
		"academic_year": inv.academic_year,
		"expires": expires,
		"email": inv.email,
		"emailed": emailed,
		"link": url,
		"message": url
		and (
			f"เรียน {inv.student_name or inv.student} ขอความกรุณาตอบ{title} ปีการศึกษา "
			f"{inv.academic_year} ได้ที่ลิงก์ {url} (ใช้ได้ครั้งเดียว ถึงวันที่ {expires})"
		),
	}


@frappe.whitelist()
def get_links(invitations: list | str) -> list[dict]:
	"""The working link of each invitation the user can open and that has no response yet. Each link
	shown is logged on its Access Link."""
	names = frappe.parse_json(invitations) if isinstance(invitations, str) else invitations
	out, titles = [], {}
	for name in names:
		inv = frappe.get_doc(INVITATION, name)
		inv.check_permission("read")
		if inv.status == "Responded":
			continue
		links = open_links({"reference_doctype": INVITATION, "reference_name": inv.name, "purpose": PURPOSE})
		if not links:
			continue
		if inv.instrument not in titles:
			titles[inv.instrument] = _survey_title(inv.instrument)
		out.append(_row(inv, titles[inv.instrument], reveal(links[0]), links[0].expires_on))
	return out


def _survey_title(instrument: str) -> str:
	inst = frappe.db.get_value(
		"TABEE Survey Instrument", instrument, ["measure", "title_th", "title_en"], as_dict=True
	)
	return inst.title_th or inst.title_en or inst.measure


def _email_link(inv, url: str, days: int) -> None:
	title = _survey_title(inv.instrument)
	frappe.sendmail(
		recipients=[inv.email],
		subject=title,
		message=_(
			"<p>Dear {0},</p><p>Please answer the {1} for academic year {2}:</p>"
			'<p><a href="{3}">{3}</a></p><p>The link works once and expires in {4} days.</p>'
		).format(
			frappe.utils.escape_html(inv.student_name or inv.student), title, inv.academic_year, url, days
		),
		reference_doctype=INVITATION,
		reference_name=inv.name,
	)


# Guest API used by the survey page -----------------------------------------------------------------


class AlreadyAnswered(frappe.PermissionError):
	pass


def _open(token: str):
	try:
		link = get_link(token, PURPOSE)
	except frappe.PermissionError:
		# A link closes once its survey is answered: say so instead of "revoked".
		name = frappe.db.get_value(
			"Access Link", {"token_hash": hash_token(token or ""), "purpose": PURPOSE}, "reference_name"
		)
		if name and frappe.db.get_value(INVITATION, name, "status") == "Responded":
			raise AlreadyAnswered(_("This survey has already been answered. Thank you.")) from None
		raise
	if link.reference_doctype != INVITATION:
		raise frappe.PermissionError(_("This link is not valid."))
	inv = frappe.get_doc(INVITATION, link.reference_name)
	if inv.status == "Responded":
		raise AlreadyAnswered(_("This survey has already been answered. Thank you."))
	inst = frappe.get_doc("TABEE Survey Instrument", inv.instrument)
	if not inst.run_in_system:
		raise frappe.PermissionError(_("This survey is closed."))
	return link, inv, inst


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=60, seconds=60)
def get_survey(token: str) -> dict:
	"""The questions for the link's student. Question numbers are 1-based positions. An answered survey
	returns only `{"answered": True}`, so the page can thank the student instead of showing an error."""
	try:
		_link, inv, inst = _open(token)
	except AlreadyAnswered:
		return {"answered": True}
	return {
		"title_th": inst.title_th,
		"title_en": inst.title_en,
		"intro": inst.intro,
		"scale_min": inst.scale_min,
		"scale_max": inst.scale_max,
		"academic_year": inv.academic_year,
		"student_name": inv.student_name,
		"questions": [
			{"no": i, "question_th": q.question_th, "question_en": q.question_en}
			for i, q in enumerate(inst.questions, 1)
		],
	}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60)
def submit_survey(token: str, scores: dict | str) -> dict:
	"""Save the answers: `scores` maps question number to score. Every question must be answered."""
	link, inv, inst = _open(token)
	scores = frappe.parse_json(scores) if isinstance(scores, str) else scores
	answers = []
	for i, q in enumerate(inst.questions, 1):
		value = scores.get(str(i), scores.get(i))
		if value in (None, ""):
			frappe.throw(_("Please answer question {0}.").format(i))
		answers.append({"question_no": i, "pi": q.pi, "question": q.question_th, "score": cint(value)})
	response = frappe.get_doc(
		{
			"doctype": "TABEE Survey Response",
			"instrument": inst.name,
			"academic_year": inv.academic_year,
			"student": inv.student,
			"invitation": inv.name,
			"answers": answers,
		}
	)
	response.insert(ignore_permissions=True)
	mark_used(link)
	return {"ok": True}


# Aggregation ---------------------------------------------------------------------------------------


def aggregate(instrument: str, academic_year: str) -> dict:
	"""Per PI: average score on the instrument's scale, % of answers at or above the year's pass level
	(after conversion to 0-4), and the number of answers. Answers without a PI are left out."""
	inst = frappe.get_doc("TABEE Survey Instrument", instrument)
	policy = get_policy(inst.curriculum, academic_year, required=False)
	pass_level = policy.pass_level if policy else 2
	responses = frappe.get_all(
		"TABEE Survey Response", {"instrument": instrument, "academic_year": academic_year}, pluck="name"
	)
	rows = frappe.get_all(
		"TABEE Survey Response Answer",
		{"parent": ["in", responses or [""]], "parenttype": "TABEE Survey Response", "pi": ["is", "set"]},
		["pi", "question", "score"],
	)
	by_pi: dict[str, dict] = {}
	for r in rows:
		entry = by_pi.setdefault(r.pi, {"question": r.question, "scores": []})
		entry["scores"].append(r.score)
	items = {}
	for pi, entry in by_pi.items():
		s = entry["scores"]
		items[pi] = {
			"pi": pi,
			"item": entry["question"],
			"score": round(sum(s) / len(s), 4),
			"percent_pass": round(
				100 * sum(1 for x in s if to_level(x, inst.scale_min, inst.scale_max) >= pass_level) / len(s),
				2,
			),
			"responses": len(s),
		}
	return {
		"respondents": len(responses),
		"invited": frappe.db.count(INVITATION, {"instrument": instrument, "academic_year": academic_year}),
		"items": [items[pi] for pi in sorted(items, key=pi_sort_key)],
	}
