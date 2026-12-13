# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document


class Section(Document):
	def validate(self):
		self.section_number = (self.section_number or "").strip()
		if not re.fullmatch(r"\d{3}", self.section_number):
			frappe.throw(_("Section Number must be three digits, for example 001 or 701."))
