"""Rounds and the evaluations they generate.

A round copies its part of the Capstone Plan when created (CLO rows, IE-Project fields, required
submissions), its members from the group and its committee from the project track. `expected_cells`
says, for one evaluation, which cells the evaluator fills: it drives the evaluator sheet and the
"required" check."""

import frappe
from frappe import _

from ie_edu.capstone.types import person_name, type_for

LETTER_GRADES = ("A", "B+", "B", "C+", "C", "D+", "D", "F")
PASS_FAIL = ("Pass", "Fail")


def fill_committee_names(doc) -> None:
	"""Set each committee row's member type from its role, and its name; no one twice."""
	seen = set()
	for row in doc.committee:
		row.member_type = type_for(row.role)
		if row.member in seen:
			frappe.throw(_("Committee row {0}: {1} is listed twice.").format(row.idx, row.member))
		seen.add(row.member)
		row.member_name = person_name(row.member_type, row.member)


def clo_label(number: int) -> str:
	return f"CLO {number}"


def active_members(round_doc) -> list:
	return list(round_doc.members)


def expected_cells(evaluation, round_doc=None) -> list[frappe._dict]:
	"""The cells one evaluator fills in one round. Each cell: student (None for the group), field,
	clo_number (TABEE cells), kind (pass_fail / letter / number / text / clo), min, max, required."""
	r = round_doc or frappe.get_doc("Capstone Round", evaluation.round)
	role = evaluation.evaluator_role
	members = active_members(r)
	cells = []

	def add(student, field, kind, required, clo=None, lo=None, hi=None):
		cells.append(
			frappe._dict(
				student=student,
				field=field,
				clo_number=clo,
				kind=kind,
				min=lo,
				max=hi,
				required=int(required),
			)
		)

	if role != "Student":
		kinds = {"Pass/Fail": "pass_fail", "Letter Grade": "letter", "Number": "number", "Text": "text"}
		for f in r.ie_fields:
			if f.evaluator != role:
				continue
			kind = kinds[f.field_type]
			if f.applies_to == "Each Student":
				for m in members:
					add(m.student, f.label, kind, f.required, lo=f.min_value, hi=f.max_value)
			else:
				add(None, f.label, kind, f.required, lo=f.min_value, hi=f.max_value)
				if f.applies_to == "Group, per member optional":
					# a member's cell overrides the group value; empty means "same as the group"
					for m in members:
						add(m.student, f.label, kind, False, lo=f.min_value, hi=f.max_value)

	tick = {
		"Departmental Committee": "committee",
		"External Committee": "external",
		"Advisor": "advisor",
	}.get(role)
	for c in r.clo_rows:
		if tick and c.get(tick):
			targets = [None] if role != "Advisor" else [m.student for m in members]
			if role == "Advisor" and c.same_for_group:
				continue  # the committee's score applies to everyone
			for student in targets:
				add(student, clo_label(c.clo_number), "clo", True, clo=c.clo_number, lo=0, hi=4)
		if role == "Student" and not c.same_for_group:
			for m in members:
				if (m.student == evaluation.evaluator and c.self_rating) or (
					m.student != evaluation.evaluator and c.peer
				):
					add(m.student, clo_label(c.clo_number), "clo", True, clo=c.clo_number, lo=0, hi=4)
	return cells


def check_value(cell, value) -> str | None:
	"""Problem with a value for a cell, or None."""
	if value in (None, ""):
		return None
	if cell.kind == "pass_fail" and value not in PASS_FAIL:
		return _("{0}: use Pass or Fail").format(cell.field)
	if cell.kind == "letter" and value not in LETTER_GRADES:
		return _("{0}: use a letter grade ({1})").format(cell.field, ", ".join(LETTER_GRADES))
	if cell.kind in ("number", "clo"):
		try:
			number = float(value)
		except TypeError, ValueError:
			return _("{0}: enter a number").format(cell.field)
		lo, hi = cell.min, cell.max
		if (lo is not None and number < lo) or (hi is not None and number > hi):
			return _("{0}: must be {1} to {2}").format(cell.field, lo, hi)
	return None


def needed_evaluators(round_doc) -> list[dict]:
	"""Who evaluates this round, from its copied CLO rows and IE-Project fields."""
	r = round_doc
	uses = {
		role: any(f.evaluator == role for f in r.ie_fields)
		for role in ("Departmental Committee", "External Committee", "Advisor")
	}
	uses["Departmental Committee"] |= any(c.committee for c in r.clo_rows)
	uses["External Committee"] |= any(c.external for c in r.clo_rows)
	uses["Advisor"] |= any(c.advisor and not c.same_for_group for c in r.clo_rows)
	students = any((c.peer or c.self_rating) and not c.same_for_group for c in r.clo_rows)

	out = []
	for row in r.committee:
		if uses.get(row.role):
			out.append(
				{
					"evaluator_role": row.role,
					"evaluator": row.member,
					"evaluator_name": row.member_name,
				}
			)
	if uses["Advisor"]:
		for code in dict.fromkeys(c for c in (r.advisor, r.co_advisor) if c):
			out.append(
				{
					"evaluator_role": "Advisor",
					"evaluator": code,
					"evaluator_name": frappe.db.get_value("IE Faculty", code, "full_name_th"),
				}
			)
	if students:
		for m in active_members(r):
			out.append(
				{"evaluator_role": "Student", "evaluator": m.student, "evaluator_name": m.student_name}
			)
	return out


def evaluator_key(d) -> tuple:
	return (d.get("evaluator_role"), d.get("evaluator"))


def generate_evaluations(round_doc) -> int:
	"""Create the missing evaluations of a round (never duplicates; cancelled ones are not revived)."""
	existing = {
		evaluator_key(e)
		for e in frappe.get_all(
			"Capstone Evaluation",
			{"round": round_doc.name},
			["evaluator_role", "evaluator"],
		)
	}
	created = 0
	for d in needed_evaluators(round_doc):
		if evaluator_key(d) in existing:
			continue
		frappe.get_doc({"doctype": "Capstone Evaluation", "round": round_doc.name, **d}).insert(
			ignore_permissions=True
		)
		created += 1
	created += generate_complexity_reviews(round_doc)
	# bring pending evaluations in step with the round (members, copied plan)
	for name in frappe.get_all(
		"Capstone Evaluation", {"round": round_doc.name, "status": "Pending"}, pluck="name"
	):
		frappe.get_doc("Capstone Evaluation", name).save(ignore_permissions=True)
	return created


def generate_complexity_reviews(round_doc) -> int:
	"""Complexity Reviews for the plan's complexity round: one per group and reviewer, once per year."""
	from ie_edu.capstone.doctype.capstone_plan.capstone_plan import get_plan

	plan = get_plan(round_doc.curriculum, round_doc.academic_year, required=False)
	if not plan or plan.complexity_round != round_doc.round_type:
		return 0
	reviewers = []
	if plan.complexity_advisor:
		for code in dict.fromkeys(c for c in (round_doc.advisor, round_doc.co_advisor) if c):
			reviewers.append(("Advisor", code))
	for row in round_doc.committee:
		if row.role == "Departmental Committee" and plan.complexity_committee:
			reviewers.append((row.role, row.member))
		if row.role == "External Committee" and plan.complexity_external:
			reviewers.append((row.role, row.member))
	created = 0
	for role, person in reviewers:
		if frappe.db.exists(
			"Capstone Complexity Review",
			{"group": round_doc.group, "reviewer": person, "status": ["!=", "Cancelled"]},
		):
			continue
		frappe.get_doc(
			{
				"doctype": "Capstone Complexity Review",
				"group": round_doc.group,
				"round": round_doc.name,
				"reviewer_role": role,
				"reviewer": person,
			}
		).insert(ignore_permissions=True)
		created += 1
	return created


def decision_suggestion(round_name: str) -> dict:
	"""Each departmental committee member's pass/fail and the majority, as a suggestion for staff."""
	r = frappe.get_doc("Capstone Round", round_name)
	field = next(
		(
			f.label
			for f in r.ie_fields
			if f.evaluator == "Departmental Committee" and f.field_type == "Pass/Fail"
		),
		None,
	)
	votes = []
	for e in frappe.get_all(
		"Capstone Evaluation",
		{"round": round_name, "evaluator_role": "Departmental Committee", "status": ["!=", "Cancelled"]},
		["name", "evaluator_name", "status"],
	):
		value = (
			frappe.db.get_value(
				"Capstone Evaluation Entry",
				{
					"parent": e.name,
					"parenttype": "Capstone Evaluation",
					"field": field,
					"student": ["is", "not set"],
				},
				"value",
			)
			if field
			else None
		)
		votes.append({"evaluator": e.evaluator_name, "status": e.status, "vote": value})
	passes = sum(1 for v in votes if v["vote"] == "Pass")
	fails = sum(1 for v in votes if v["vote"] == "Fail")
	majority = "Pass" if passes > len(votes) / 2 else "Fail" if fails > len(votes) / 2 else None
	return {"votes": votes, "majority": majority}
