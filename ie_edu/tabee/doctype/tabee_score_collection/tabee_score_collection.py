# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.tabee.utils import to_whole_level


class TABEEScoreCollection(Document):
	def validate(self):
		portfolio = frappe.get_doc("TABEE Course Portfolio", self.portfolio)
		if self.clo_number not in {r.clo_number for r in portfolio.clos}:
			frappe.throw(_("CLO {0} is not in portfolio {1}.").format(self.clo_number, self.portfolio))
		filters = {"portfolio": self.portfolio, "clo_number": self.clo_number, "docstatus": ["<", 2]}
		if not self.is_new():
			filters["name"] = ["!=", self.name]
		other = frappe.db.exists("TABEE Score Collection", filters)
		if other:
			frappe.throw(_("Score collection {0} already exists for this CLO.").format(other))
		scale = frappe.get_doc("Grading Scale", self.grading_scale) if self.grading_scale else None
		sections = {r.section for r in portfolio.sections}
		seen, other_curriculum = set(), 0
		for row in self.rows:
			if row.student in seen:
				frappe.throw(_("Row {0}: student {1} appears twice.").format(row.idx, row.student))
			seen.add(row.student)
			if scale:
				if row.raw_score is None:
					frappe.throw(_("Row {0}: enter the raw score.").format(row.idx))
				row.level = scale.to_level(row.raw_score)
			if row.level is None or not 0 <= row.level <= 4:
				frappe.throw(_("Row {0}: level must be 0 to 4.").format(row.idx))
			if sections and row.section and row.section not in sections:
				frappe.throw(_("Row {0}: section {1} is not in this portfolio.").format(row.idx, row.section))
			row.other_curriculum = int(
				frappe.db.get_value("Student", row.student, "curriculum") != portfolio.curriculum
			)
			other_curriculum += row.other_curriculum
		if other_curriculum:
			frappe.msgprint(
				_(
					"{0} students belong to another curriculum (marked in the table); they are left out of the CLO result."
				).format(other_curriculum),
				indicator="orange",
			)

	def on_submit(self):
		if not self.rows:
			frappe.throw(_("Add at least one student."))
		counts = [0] * 5
		for row in self.rows:
			# students from another curriculum count in grades, not in CLO results
			if not row.other_curriculum:
				counts[to_whole_level(row.level)] += 1
		self._set_result(counts, self.name)

	def on_cancel(self):
		self._set_result([0] * 5, None)

	def _set_result(self, counts, collection):
		portfolio = frappe.get_doc("TABEE Course Portfolio", self.portfolio)
		row = next((r for r in portfolio.clo_results if r.clo_number == self.clo_number), None)
		if not row:
			row = portfolio.append("clo_results", {"clo_number": self.clo_number})
		row.source = "Score Collection" if collection else "Manual"
		row.score_collection = collection
		for i, n in enumerate(counts):
			row.set(f"count_{i}", n)
		portfolio.flags.system_update = True
		portfolio.save(ignore_permissions=True)
