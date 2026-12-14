# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.academics.access import revoke_links


class TABEESurveyInvitation(Document):
	def validate(self):
		if not frappe.db.get_value("TABEE Survey Instrument", self.instrument, "run_in_system"):
			frappe.throw(_("{0} does not run in the system.").format(self.instrument))
		if frappe.db.get_value("Student", self.student, "curriculum") != self.curriculum:
			frappe.throw(_("Student {0} is not in curriculum {1}.").format(self.student, self.curriculum))
		duplicate = frappe.db.exists(
			"TABEE Survey Invitation",
			{
				"instrument": self.instrument,
				"academic_year": self.academic_year,
				"student": self.student,
				"name": ["!=", self.name or ""],
			},
		)
		if duplicate:
			frappe.throw(_("Student {0} is already invited: {1}.").format(self.student, duplicate))

	def on_trash(self):
		if self.status == "Responded":
			frappe.throw(_("This student has responded. Delete the response first."))
		revoke_links(self.doctype, self.name)
