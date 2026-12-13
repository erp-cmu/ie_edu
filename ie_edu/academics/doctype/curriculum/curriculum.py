# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class Curriculum(Document):
	def before_naming(self):
		self._normalize()

	def validate(self):
		self._normalize()
		if not (self.curriculum_name_th or self.curriculum_name_en):
			frappe.throw(_("Enter the curriculum name in Thai or English."))

	def _normalize(self):
		self.abbreviation = (self.abbreviation or "").strip().upper()
		if self.revision_year_th:
			self.revision_year_en = self.revision_year_th - 543
