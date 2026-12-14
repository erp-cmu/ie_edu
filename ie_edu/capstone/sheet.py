"""Evaluator links and the guest API behind the evaluator sheet (the sheet itself is phase 6).

Each evaluator gets one link per run and round type, covering all their evaluations in it: a committee
member sees one row per group, an advisor one row per student of each of their groups, a student a row
per groupmate and one for themself. The link's Access Link points at the person (IE Faculty, Capstone
External Evaluator or Student); its stage names the run and round type."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint

from ie_edu.academics.access import DEFAULT_DAYS, create_link, get_link, revoke_links
from ie_edu.capstone import rounds
from ie_edu.capstone.types import EMAIL_FIELD
from ie_edu.tabee.utils import is_manager

PURPOSE = "Capstone Evaluation"


def stage_key(academic_year: str, semester: str, round_type: str) -> str:
	return f"{academic_year}/{semester} {round_type}"


def _email(doctype: str, name: str) -> str | None:
	return frappe.db.get_value(doctype, name, EMAIL_FIELD[doctype])


@frappe.whitelist()
def send_links(track: str, round_type: str, days: int = DEFAULT_DAYS, email: int = 1) -> list[dict]:
	"""One link per evaluator with pending evaluations in the track's rounds of this type. The link
	covers all their evaluations of the run and round type (other tracks included). Earlier links for
	the same run and round type are revoked. Links are returned once."""
	if not is_manager():
		frappe.throw(_("Only staff can send evaluator links."), frappe.PermissionError)
	t = frappe.get_doc("Capstone Project Track", track)
	stage = stage_key(t.academic_year, t.semester, round_type)
	track_rounds = frappe.get_all(
		"Capstone Round",
		{"group": ["in", [p.group for p in t.projects] or [""]], "round_type": round_type},
		pluck="name",
	)
	evaluations = frappe.get_all(
		"Capstone Evaluation",
		{"round": ["in", track_rounds or [""]], "status": "Pending"},
		["name", "evaluator_type", "evaluator", "evaluator_name", "round"],
	)
	people = {}
	for e in evaluations:
		people.setdefault((e.evaluator_type, e.evaluator), e.evaluator_name)
	out, email_ready = [], None
	for (doctype, name), person_name in sorted(people.items()):
		revoke_links(doctype, name, stage)
		address = _email(doctype, name)
		url = create_link(
			PURPOSE, doctype, name, email=address, recipient_name=person_name, stage=stage, days=cint(days)
		)
		emailed = False
		if cint(email) and address and email_ready is not False:
			try:
				frappe.sendmail(
					recipients=[address],
					subject=_("Capstone {0} evaluation").format(round_type),
					message=_(
						"<p>Dear {0},</p><p>Please fill in the capstone {1} evaluation:</p>"
						'<p><a href="{2}">{2}</a></p><p>The link expires in {3} days.</p>'
					).format(frappe.utils.escape_html(person_name or ""), round_type, url, cint(days)),
				)
				emailed = email_ready = True
			except frappe.OutgoingEmailError:
				frappe.clear_last_message()
				email_ready = False
		out.append(
			{
				"evaluator": name,
				"evaluator_name": person_name,
				"type": doctype,
				"email": address,
				"emailed": emailed,
				"link": url,
			}
		)
	if email_ready is False:
		frappe.msgprint(
			_("No outgoing email account is set up, so no email was sent. Hand out the links instead."),
			indicator="orange",
		)
	return out


def _open(token: str):
	link = get_link(token, PURPOSE, touch=True)
	year_semester, round_type = link.stage.split(" ", 1)
	academic_year, semester = year_semester.split("/")
	names = frappe.get_all(
		"Capstone Evaluation",
		{
			"evaluator_type": link.reference_doctype,
			"evaluator": link.reference_name,
			"academic_year": academic_year,
			"semester": semester,
			"round_type": round_type,
			"status": ["!=", "Cancelled"],
		},
		pluck="name",
		order_by="round",
	)
	return link, round_type, names


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=120, seconds=60)
def get_sheet(token: str) -> dict:
	"""Everything the evaluator fills: per evaluation the group, the cells and current values."""
	link, round_type, names = _open(token)
	sheets = []
	for name in names:
		e = frappe.get_doc("Capstone Evaluation", name)
		r = frappe.get_doc("Capstone Round", e.round)
		values = {(x.student or None, x.field): x.value for x in e.entries}
		members = {m.student: m.student_name for m in r.members}
		artifacts = {rounds.clo_label(c.clo_number): c.artifact for c in r.clo_rows}
		sheets.append(
			{
				"evaluation": e.name,
				"role": e.evaluator_role,
				"status": e.status,
				"round": r.name,
				"round_open": r.status == "Open",
				"group": r.group,
				"sections": r.sections_label,
				"project_title": frappe.db.get_value("Capstone Group", r.group, "project_title"),
				"members": members,
				"cells": [
					{
						**c,
						"student_name": members.get(c.student) if c.student else None,
						"hint": artifacts.get(c.field),
						"value": values.get((c.student, c.field)),
					}
					for c in rounds.expected_cells(e, r)
				],
				"submissions": frappe.get_all(
					"Capstone Submission", {"round": r.name}, ["name", "document_type", "uploaded_on"]
				),
			}
		)
	return {"evaluator": link.recipient_name, "round_type": round_type, "sheets": sheets}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=60, seconds=60)
def save_sheet(token: str, evaluation: str, values: list | str, submit: int = 0) -> dict:
	"""Save one evaluation's cells ({student, field, value}); with submit, also submit it."""
	_link, _round_type, names = _open(token)
	if evaluation not in names:
		raise frappe.PermissionError(_("This evaluation is not on your sheet."))
	e = frappe.get_doc("Capstone Evaluation", evaluation)
	if frappe.db.get_value("Capstone Round", e.round, "status") != "Open":
		frappe.throw(_("This round has a decision; ask the staff to reopen it."))
	e.set_values(frappe.parse_json(values) if isinstance(values, str) else values)
	e.save(ignore_permissions=True)
	if cint(submit):
		e.submit_evaluation()
	return {"status": e.status, "missing": e.missing()}


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=60, seconds=60)
def download_submission(token: str, submission: str):
	"""Serve a group's file to an evaluator whose sheet includes the round."""
	_link, _round_type, names = _open(token)
	round_name = frappe.db.get_value("Capstone Submission", submission, "round")
	rounds_on_sheet = set(
		frappe.get_all("Capstone Evaluation", {"name": ["in", names or [""]]}, pluck="round")
	)
	if round_name not in rounds_on_sheet:
		raise frappe.PermissionError(_("This file is not on your sheet."))
	url = frappe.db.get_value("Capstone Submission", submission, "file")
	f = frappe.get_doc("File", {"file_url": url})
	frappe.local.response.filename = f.file_name
	frappe.local.response.filecontent = f.get_content()
	frappe.local.response.type = "download"
