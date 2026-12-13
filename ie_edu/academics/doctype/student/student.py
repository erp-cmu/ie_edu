# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document


class Student(Document):
	def validate(self):
		self.student_id = (self.student_id or "").strip()
		if not re.fullmatch(r"\d{9}", self.student_id):
			frappe.throw(_("Student ID must be nine digits."))
		if self.name_en:
			self.name_en = " ".join(self.name_en.split())
		if not (self.firstname_th or self.name_en):
			frappe.throw(_("Enter a Thai or an English name."))
		self.full_name_th = " ".join(p for p in [self.firstname_th, self.lastname_th] if p) or self.name_en
