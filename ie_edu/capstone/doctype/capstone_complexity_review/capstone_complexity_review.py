# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.capstone.doctype.capstone_plan.capstone_plan import get_plan
from ie_edu.capstone.people import fixed_after_creation, person_name, type_for


class CapstoneComplexityReview(Document):
	def _validate_links(self):
		self.reviewer_type = type_for(self.reviewer_role)
		super()._validate_links()

	def before_insert(self):
		self.reviewer_type = type_for(self.reviewer_role)
		if not self.items:
			for c in frappe.get_all(
				"TABEE Complexity Criterion",
				{"active": 1},
				["name", "number", "description_th", "mandatory"],
				order_by="number",
			):
				self.append(
					"items",
					{
						"criterion": c.name,
						"number": c.number,
						"description": c.description_th,
						"mandatory": c.mandatory,
					},
				)

	def validate(self):
		self.reviewer_type = type_for(self.reviewer_role)
		fixed_after_creation(self, ("group", "round", "reviewer_role", "reviewer"))
		self.reviewer_name = person_name(self.reviewer_type, self.reviewer)
		for item in self.items:
			if item.meets and not (item.justification or "").strip():
				frappe.throw(_("Criterion {0}: give a justification when it is met.").format(item.number))
		self.criteria_met = sum(1 for i in self.items if i.meets)
		g = frappe.db.get_value("Capstone Group", self.group, ["curriculum", "academic_year"], as_dict=True)
		plan = get_plan(g.curriculum, g.academic_year, required=False)
		minimum = plan.complexity_min_criteria if plan else 4
		mandatory_met = all(i.meets for i in self.items if i.mandatory)
		self.result = "Pass" if mandatory_met and self.criteria_met >= minimum else "Fail"

	def on_update(self):
		update_group_result(self.group)

	def on_trash(self):
		frappe.db.after_commit.add(lambda: update_group_result(self.group))

	@frappe.whitelist()
	def submit_review(self):
		if self.status != "Pending":
			frappe.throw(_("This review is {0}.").format(self.status))
		self.status = "Submitted"
		self.save(ignore_permissions=True)


def update_group_result(group: str) -> None:
	"""Majority of submitted reviews: pass when more than half pass, fail when more than half fail,
	otherwise undecided."""
	results = frappe.get_all(
		"Capstone Complexity Review", {"group": group, "status": "Submitted"}, pluck="result"
	)
	if not results:
		value = None
	else:
		passes, fails = results.count("Pass"), results.count("Fail")
		value = "Pass" if passes > len(results) / 2 else "Fail" if fails > len(results) / 2 else "Undecided"
	frappe.db.set_value("Capstone Group", group, "complexity_result", value, update_modified=False)
