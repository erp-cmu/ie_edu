# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.tabee.utils import validate_bachelor


class TABEEAssessmentPolicy(Document):
	def validate(self):
		validate_bachelor(self.curriculum)
		if not 0 <= (self.pass_level or 0) <= 4:
			frappe.throw(_("Pass Level must be 0 to 4."))
		if not 0 <= (self.pass_rate or 0) <= 100:
			frappe.throw(_("Pass Rate must be 0 to 100%."))
		if round((self.direct_weight or 0) + (self.indirect_weight or 0), 6) != 100:
			frappe.throw(_("Direct and Indirect Weight must add up to 100%."))
		if round((self.advisor_weight or 0) + (self.peer_weight or 0), 6) != 100:
			frappe.throw(_("Advisor and Peer Weight must add up to 100%."))
		if not 1 <= (self.complexity_min_criteria or 0) <= 7:
			frappe.throw(_("Minimum Complexity Criteria must be 1 to 7."))


@frappe.whitelist()
def copy_to_year(policy: str, academic_year: str) -> str:
	"""Start a new year's policy as a copy of an existing one."""
	frappe.only_for(["EDU Manager", "System Manager"])
	source = frappe.get_doc("TABEE Assessment Policy", policy)
	new = frappe.copy_doc(source)
	new.academic_year = academic_year
	new.insert()
	return new.name
