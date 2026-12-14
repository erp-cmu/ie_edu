# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from ie_edu.academics.access import revoke_links

INVITATION = "TABEE Survey Invitation"


class TABEESurveyResponse(Document):
	def validate(self):
		inst = frappe.get_doc("TABEE Survey Instrument", self.instrument)
		if not inst.run_in_system:
			frappe.throw(_("{0} does not run in the system.").format(self.instrument))
		duplicate = frappe.db.exists(
			"TABEE Survey Response",
			{
				"instrument": self.instrument,
				"academic_year": self.academic_year,
				"student": self.student,
				"name": ["!=", self.name or ""],
			},
		)
		if duplicate:
			frappe.throw(_("Student {0} has already responded: {1}.").format(self.student, duplicate))
		if len(self.answers) != len(inst.questions):
			frappe.throw(_("Answer all {0} questions (use Load Questions).").format(len(inst.questions)))
		for a in self.answers:
			if a.score is None or not inst.scale_min <= a.score <= inst.scale_max:
				frappe.throw(
					_("Question {0}: the score must be {1} to {2}.").format(
						a.question_no, inst.scale_min, inst.scale_max
					)
				)
		if not self.invitation:
			self.invitation = frappe.db.get_value(
				INVITATION,
				{"instrument": self.instrument, "academic_year": self.academic_year, "student": self.student},
			)
		if not self.submitted_on:
			self.submitted_on = now_datetime()

	def after_insert(self):
		if self.invitation:
			frappe.db.set_value(
				INVITATION,
				self.invitation,
				{"status": "Responded", "responded_on": self.submitted_on, "response": self.name},
			)
			revoke_links(INVITATION, self.invitation)

	def on_trash(self):
		if self.invitation:
			frappe.db.set_value(
				INVITATION, self.invitation, {"status": "Not Sent", "responded_on": None, "response": None}
			)
