# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class AcademicYear(Document):
	def validate(self):
		if not self.year_th or self.year_th < 2500:
			frappe.throw(_("Year (TH) must be a Buddhist year, for example 2569."))
		self.year_en = self.year_th - 543
		if self.start_date and self.end_date and self.start_date > self.end_date:
			frappe.throw(_("Start Date must be before End Date."))
