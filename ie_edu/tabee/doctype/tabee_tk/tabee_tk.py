# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.tabee.utils import validate_bachelor


class TABEETK(Document):
	def validate(self):
		validate_bachelor(self.curriculum)
		if isinstance(self.number, str):
			self.number = " ".join(self.number.split())
		if frappe.db.exists(
			self.doctype, {"curriculum": self.curriculum, "number": self.number, "name": ["!=", self.name]}
		):
			frappe.throw(_("TK {0} already exists in {1}.").format(self.number, self.curriculum))
