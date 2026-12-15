# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from ie_edu.capstone import rounds
from ie_edu.capstone.people import fixed_after_creation, person_name, type_for


class CapstoneEvaluation(Document):
	def _validate_links(self):
		self.evaluator_type = type_for(self.evaluator_role)
		super()._validate_links()

	def before_insert(self):
		self.evaluator_type = type_for(self.evaluator_role)
		self.sync_cells()

	def validate(self):
		self.evaluator_type = type_for(self.evaluator_role)
		fixed_after_creation(self, ("round", "evaluator_role", "evaluator"))
		self.evaluator_name = person_name(self.evaluator_type, self.evaluator)
		if self.status == "Pending" and not self.is_new():
			self.sync_cells()
		cells = {(c.student or None, c.field): c for c in rounds.expected_cells(self)}
		problems = []
		for e in self.entries:
			cell = cells.get((e.student or None, e.field))
			if not cell:
				continue  # a cell the round no longer asks for (kept on submitted evaluations)
			value = (e.value or "").strip()
			e.value = value or None
			problem = rounds.check_value(cell, value)
			if problem:
				problems.append(problem + (f" ({e.student})" if e.student else ""))
			e.score = float(value) if cell.kind in ("number", "clo") and value else None
		if problems:
			frappe.throw("; ".join(problems))

	def sync_cells(self) -> None:
		"""One row per cell the evaluator fills, in sheet order, keeping values already entered. Rows
		for cells no longer asked (for example a removed member) are dropped."""
		values = {(e.student or None, e.field): e.value for e in self.entries}
		self.set(
			"entries",
			[
				{
					"student": c.student,
					"field": c.field,
					"clo_number": c.clo_number,
					"value": values.get((c.student, c.field)),
				}
				for c in rounds.expected_cells(self)
			],
		)

	def missing(self) -> list[str]:
		have = {(e.student or None, e.field) for e in self.entries if e.value not in (None, "")}
		return [
			f"{c.field}" + (f" ({c.student})" if c.student else "")
			for c in rounds.expected_cells(self)
			if c.required and (c.student or None, c.field) not in have
		]

	def set_values(self, values: list[dict]) -> None:
		"""Set cell values from {student, field, value}; cells not listed keep their value."""
		if self.status != "Pending":
			frappe.throw(_("This evaluation is {0}.").format(self.status))
		rows = {(e.student or None, e.field): e for e in self.entries}
		for v in values:
			key = (v.get("student") or None, v["field"])
			if key not in rows:
				frappe.throw(_("{0} is not asked of this evaluator.").format(v["field"]))
			value = v.get("value")
			rows[key].value = None if value in (None, "") else str(value).strip()

	@frappe.whitelist()
	def submit_evaluation(self):
		if self.status != "Pending":
			frappe.throw(_("This evaluation is {0}.").format(self.status))
		missing = self.missing()
		if missing:
			frappe.throw(_("Still to fill: {0}.").format(", ".join(missing)))
		self.status, self.submitted_on = "Submitted", now_datetime()
		self.save(ignore_permissions=True)

	@frappe.whitelist()
	def reopen(self):
		frappe.only_for(["EDU Manager", "System Manager"])
		if frappe.db.get_value("Capstone Round", self.round, "status") != "Open":
			frappe.throw(_("The round has a decision; clear it first."))
		self.status, self.submitted_on = "Pending", None
		self.save()
