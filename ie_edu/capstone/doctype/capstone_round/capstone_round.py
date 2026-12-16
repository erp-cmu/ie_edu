# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

from ie_edu.academics import rubric
from ie_edu.capstone import rounds
from ie_edu.capstone.doctype.capstone_plan.capstone_plan import get_plan
from ie_edu.capstone.people import type_for


class CapstoneRound(Document):
	def _validate_links(self):
		# the role decides each committee member's DocType; set it before Frappe checks the links
		for row in self.committee:
			row.member_type = type_for(row.role)
		super()._validate_links()

	def before_insert(self):
		group = frappe.get_doc("Capstone Group", self.group)
		if group.status == "Withdrawn":
			frappe.throw(_("Group {0} has withdrawn.").format(self.group))
		self.advisor = self.advisor or group.advisor
		self.co_advisor = self.co_advisor or group.co_advisor
		previous = frappe.get_all(
			"Capstone Round",
			{"group": self.group, "round_type": self.round_type},
			["name", "status", "attempt"],
			order_by="attempt desc",
		)
		if self.re_round_of:
			prev = frappe.get_doc("Capstone Round", self.re_round_of)
			if prev.status != "Failed" or prev.group != self.group or prev.round_type != self.round_type:
				frappe.throw(
					_("{0} is not a failed {1} round of this group.").format(prev.name, self.round_type)
				)
		open_round = next((r.name for r in previous if r.status == "Open"), None)
		if open_round:
			frappe.throw(
				_("Group {0} already has an open {1} round: {2}.").format(
					self.group, self.round_type, open_round
				)
			)
		decided = [r for r in previous if r.status in ("Passed", "Failed")]
		if any(r.status == "Passed" for r in decided):
			frappe.throw(_("Group {0} has passed the {1} round.").format(self.group, self.round_type))
		if decided and not self.re_round_of:
			frappe.throw(
				_("Group {0} failed the {1} round ({2}); use Create Re-round on it.").format(
					self.group, self.round_type, decided[0].name
				)
			)
		if not self.re_round_of and previous and previous[0].status == "Cancelled":
			self.replaces = self.replaces or previous[0].name
		# attempts count re-rounds and restarts alike
		self.attempt = (previous[0].attempt + 1) if previous else 1
		if not self.members:
			for m in group.members:
				if m.status != "Removed":
					self.append("members", {"student": m.student, "section": m.section})
		if not self.track:
			self.track = frappe.db.get_value("Capstone Track Project", {"group": self.group}, "parent")
		if not self.committee and self.track:
			track = frappe.get_doc("Capstone Project Track", self.track)
			for row in track.committee_for(self.group, self.round_type):
				self.append("committee", row)
		self._copy_plan()

	def _copy_plan(self):
		plan = get_plan(group_value(self.group, "curriculum"), group_value(self.group, "academic_year"))
		clos = {c.clo_number: c for c in plan.clos}
		self.set("clo_rows", [])
		no_rubric = []
		for a in plan.clo_assessments_for(self.round_type):
			c = clos[a.clo_number]
			source = rubric.effective(a, c)
			if not rubric.is_complete(source):
				no_rubric.append(str(a.clo_number))
			self.append(
				"clo_rows",
				{
					"clo_number": a.clo_number,
					"clo_th": c.clo_th,
					"clo_en": c.clo_en,
					"pi": c.pi,
					"same_for_group": c.same_for_group,
					"advisor": a.advisor,
					"committee": a.committee,
					"external": a.external,
					"peer": a.peer,
					"self_rating": a.self_rating,
					"artifact": a.artifact,
					**rubric.values(source),
				},
			)
		if no_rubric:
			frappe.throw(
				_(
					"Capstone Plan {0} has no complete rubric for CLO {1} in the {2} round. Evaluators need it "
					"before scoring: fill it in the plan first."
				).format(plan.name, ", ".join(no_rubric), self.round_type),
				title=_("Rubric missing"),
			)
		self.set("ie_fields", [])
		for f in plan.fields_for(self.round_type):
			row = f.as_dict()
			for k in ("name", "parent", "parenttype", "parentfield", "idx", "doctype"):
				row.pop(k, None)
			self.append("ie_fields", row)
		self.set(
			"submission_types",
			[
				{"round_type": s.round_type, "document_type": s.document_type, "required": s.required}
				for s in plan.submissions
				if s.round_type in ("All Rounds", self.round_type)
			],
		)

	def validate(self):
		rounds.fill_committee_names(self)
		self._check_submissions()
		own = {self.advisor, self.co_advisor} - {None, ""}
		for c in self.committee:
			if c.member in own:
				frappe.throw(
					_("{0} advises this group and cannot also be on its committee.").format(c.member)
				)
		for m in self.members:
			if not m.student_name:
				m.student_name = frappe.db.get_value("Student", m.student, "full_name_th")

	def after_insert(self):
		rounds.generate_evaluations(self)

	@frappe.whitelist()
	def generate_evaluations(self) -> int:
		"""Add evaluations for committee members or students added after the round was created."""
		self.check_permission("write")
		return rounds.generate_evaluations(self)

	@frappe.whitelist()
	def decision_suggestion(self) -> dict:
		return rounds.decision_suggestion(self.name)

	@frappe.whitelist()
	def record_decision(self, decision: str, note: str | None = None, decided_on: str | None = None):
		self.check_permission("write")
		if decision not in ("Pass", "Fail"):
			frappe.throw(_("Decision is Pass or Fail."))
		self.decision, self.decision_note = decision, note
		self.decided_on = getdate(decided_on or today())
		self.status = "Passed" if decision == "Pass" else "Failed"
		self.save()

	@frappe.whitelist()
	def clear_decision(self):
		self.check_permission("write")
		if frappe.db.exists("Capstone Round", {"re_round_of": self.name}):
			frappe.throw(_("A re-round of this round exists; delete it first."))
		self.decision = self.decision_note = self.decided_on = None
		self.status = "Open"
		self.save()

	@frappe.whitelist()
	def create_re_round(self) -> str:
		self.check_permission("write")
		if self.status != "Failed":
			frappe.throw(_("Only a failed round can be repeated."))
		if frappe.db.exists("Capstone Round", {"re_round_of": self.name, "status": ["!=", "Cancelled"]}):
			frappe.throw(_("This round already has a re-round."))
		new = frappe.get_doc(
			{
				"doctype": "Capstone Round",
				"group": self.group,
				"round_type": self.round_type,
				"re_round_of": self.name,
				"track": self.track,
			}
		)
		new.insert()
		return new.name

	def _check_submissions(self):
		"""Files are private PDFs of one of the round's submission types; missing required ones only warn."""
		types = {t.document_type for t in self.submission_types}
		for row in self.submissions:
			if row.document_type not in types:
				frappe.throw(
					_("Submissions row {0}: {1} is not a submission type of this round ({2}).").format(
						row.idx, row.document_type, ", ".join(sorted(types)) or "-"
					)
				)
			if not (row.file or "").lower().endswith(".pdf"):
				frappe.throw(_("Submissions row {0}: upload a PDF file.").format(row.idx))
			if not row.file.startswith("/private/"):
				frappe.throw(
					_(
						"Submissions row {0}: upload the file as private; capstone files are served only to "
						"staff and evaluators."
					).format(row.idx)
				)
		have = {row.document_type for row in self.submissions}
		missing = [
			t.document_type for t in self.submission_types if t.required and t.document_type not in have
		]
		if missing and self.status == "Open" and not self.is_new():
			frappe.msgprint(
				_("Still to upload: {0}.").format(", ".join(missing)), indicator="orange", alert=True
			)

	@frappe.whitelist()
	def cancel_round(self, reason: str):
		"""Cancel an open round, for example after a member change: all its evaluations and complexity
		reviews are cancelled (kept as a record) and nothing of it counts. Restart it to evaluate again."""
		self.check_permission("write")
		if self.status != "Open":
			frappe.throw(_("Only an open round can be cancelled."))
		if not (reason or "").strip():
			frappe.throw(_("Give a reason."))
		self.status, self.cancel_reason, self.cancelled_on = "Cancelled", reason.strip(), getdate(today())
		self.save()
		for name in frappe.get_all("Capstone Evaluation", {"round": self.name}, pluck="name"):
			frappe.db.set_value("Capstone Evaluation", name, "status", "Cancelled")
		for name in frappe.get_all("Capstone Complexity Review", {"round": self.name}, pluck="name"):
			frappe.db.set_value("Capstone Complexity Review", name, "status", "Cancelled")
		from ie_edu.capstone.doctype.capstone_complexity_review.capstone_complexity_review import (
			update_group_result,
		)

		update_group_result(self.group)

	@frappe.whitelist()
	def restart_round(self) -> str:
		"""A new round replacing this cancelled one, with the group's current members."""
		self.check_permission("write")
		if self.status != "Cancelled":
			frappe.throw(_("Only a cancelled round can be restarted."))
		new = frappe.get_doc(
			{
				"doctype": "Capstone Round",
				"group": self.group,
				"round_type": self.round_type,
				"re_round_of": self.re_round_of,
				"replaces": self.name,
				"track": self.track,
			}
		)
		new.insert()
		return new.name

	def on_trash(self):
		if frappe.db.exists("Capstone Evaluation", {"round": self.name, "status": "Submitted"}):
			frappe.throw(_("Evaluations of this round have been submitted; it cannot be deleted."))
		for name in frappe.get_all("Capstone Evaluation", {"round": self.name}, pluck="name"):
			frappe.delete_doc("Capstone Evaluation", name, ignore_permissions=True)
		for name in frappe.get_all(
			"Capstone Complexity Review", {"round": self.name, "status": "Pending"}, pluck="name"
		):
			frappe.delete_doc("Capstone Complexity Review", name, ignore_permissions=True)
		# submitted reviews belong to the group (once a year): keep them, without the round
		frappe.db.set_value("Capstone Complexity Review", {"round": self.name}, "round", None)


def group_value(group: str, field: str):
	return frappe.db.get_value("Capstone Group", group, field)
