# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.tabee.utils import validate_bachelor


class TABEEPIAssignment(Document):
	def validate(self):
		validate_bachelor(self.curriculum)
		seen = set()
		for row in self.assignments:
			pi = frappe.db.get_value("TABEE PI", row.pi, ["curriculum", "description_th"], as_dict=True)
			if not pi or pi.curriculum != self.curriculum:
				frappe.throw(_("Row {0}: PI {1} belongs to another curriculum.").format(row.idx, row.pi))
			row.pi_description = pi.description_th
			if (row.course, row.pi) in seen:
				frappe.throw(_("Row {0}: course {1} already has PI {2}.").format(row.idx, row.course, row.pi))
			seen.add((row.course, row.pi))
		seen = set()
		for row in self.indirect:
			pi = frappe.db.get_value("TABEE PI", row.pi, ["curriculum", "description_th"], as_dict=True)
			if not pi or pi.curriculum != self.curriculum:
				frappe.throw(
					_("Indirect row {0}: PI {1} belongs to another curriculum.").format(row.idx, row.pi)
				)
			if row.pi in seen:
				frappe.throw(_("Indirect row {0}: PI {1} appears twice.").format(row.idx, row.pi))
			seen.add(row.pi)
			row.pi_description = pi.description_th

	@frappe.whitelist()
	def create_portfolios(self, semester: str, courses: list | str | None = None) -> list[str]:
		"""Create a portfolio per assigned course for the semester, with one CLO slot per PI."""
		from ie_edu.tabee.doctype.tabee_course_portfolio.tabee_course_portfolio import create_portfolios

		if isinstance(courses, str):
			courses = frappe.parse_json(courses)
		assigned = sorted({r.course for r in self.assignments})
		return create_portfolios(
			self.curriculum,
			self.academic_year,
			semester,
			[c for c in assigned if not courses or c in courses],
		)
