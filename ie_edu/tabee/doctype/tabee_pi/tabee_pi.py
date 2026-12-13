# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.tabee.utils import validate_bachelor


class TABEEPI(Document):
	def validate(self):
		validate_bachelor(self.curriculum)
		if isinstance(self.number, str):
			self.number = " ".join(self.number.split())
		if frappe.db.exists(
			self.doctype, {"curriculum": self.curriculum, "number": self.number, "name": ["!=", self.name]}
		):
			frappe.throw(_("PI {0} already exists in {1}.").format(self.number, self.curriculum))
		for field in ("po", "tk"):
			if (
				self.get(field)
				and frappe.db.get_value(f"TABEE {field.upper()}", self.get(field), "curriculum")
				!= self.curriculum
			):
				frappe.throw(
					_("{0} {1} belongs to another curriculum.").format(field.upper(), self.get(field))
				)
