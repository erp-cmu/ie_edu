# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.tabee import survey
from ie_edu.tabee.utils import validate_bachelor


class TABEESurveyInstrument(Document):
	def validate(self):
		validate_bachelor(self.curriculum)
		if self.scale_max <= self.scale_min:
			frappe.throw(_("Scale Max must be greater than Scale Min."))
		if self.run_in_system and self.measure != "Exit Survey":
			frappe.throw(
				_("Only the Exit Survey runs in the system; enter {0} results by hand.").format(self.measure)
			)
		seen = set()
		for q in self.questions:
			if not q.pi:
				continue
			if frappe.db.get_value("TABEE PI", q.pi, "curriculum") != self.curriculum:
				frappe.throw(
					_("Row {0}: PI {1} is not in curriculum {2}.").format(q.idx, q.pi, self.curriculum)
				)
			if q.pi in seen:
				frappe.throw(_("Row {0}: PI {1} already has a question.").format(q.idx, q.pi))
			seen.add(q.pi)

	@frappe.whitelist()
	def fill_questions(self, academic_year: str) -> int:
		"""Add a question for every PI the year's PI Assignment ticks for this measure and that has none.
		The question starts as the PI description, to be reworded."""
		have = {q.pi for q in self.questions}
		added = 0
		for pi in survey.pis_for_measure(self.curriculum, academic_year, self.measure):
			if pi in have:
				continue
			text = frappe.db.get_value("TABEE PI", pi, "description_th") or pi
			self.append("questions", {"pi": pi, "question_th": text})
			added += 1
		self.save()
		return added

	@frappe.whitelist()
	def invite_students(self, academic_year: str, year_admitted: int) -> dict:
		return survey.invite_students(self.name, academic_year, year_admitted)
