# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document


class Course(Document):
	def validate(self):
		self.course_number = (self.course_number or "").strip()
		if not re.fullmatch(r"\d{6}", self.course_number):
			frappe.throw(_("Course Number must be six digits, for example 255201."))
		if self.abbreviation:
			self.abbreviation = self.abbreviation.strip().upper()
