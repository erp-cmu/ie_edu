# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class AccessLink(Document):
	def validate(self):
		if not self.token_hash:
			frappe.throw(_("Access Links are created by the system."))
