# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.capstone import rubric
from ie_edu.tabee.utils import validate_bachelor

ROUNDS = ("Proposal", "Progressive", "Final")
CAPSTONE_TOOL = "Capstone Tools"
EVALUATOR_TICKS = ("advisor", "committee", "external", "peer", "self_rating")

# The initial IE-Project fields and submissions of a new plan (see the redesign plan).
DEFAULT_FIELDS = [
	("Departmental Committee", "Result", "Pass/Fail", None, None, "Group", 1),
	("Departmental Committee", "Grade", "Letter Grade", None, None, "Group", 1),
	("Departmental Committee", "Report", "Number", 0, 5, "Group", 1),
	("Departmental Committee", "Comment", "Text", None, None, "Group", 0),
	("Advisor", "Grade", "Letter Grade", None, None, "Each Student", 1),
	("External Committee", "Comment", "Text", None, None, "Group", 0),
]
DEFAULT_SUBMISSIONS = ["Report", "Slides"]


class CapstonePlan(Document):
	def before_insert(self):
		if not self.ie_fields:
			for evaluator, label, ftype, lo, hi, applies, required in DEFAULT_FIELDS:
				self.append(
					"ie_fields",
					{
						"round_type": "All Rounds",
						"evaluator": evaluator,
						"label": label,
						"field_type": ftype,
						"min_value": lo,
						"max_value": hi,
						"applies_to": applies,
						"required": required,
					},
				)
		if not self.submissions:
			for doc_type in DEFAULT_SUBMISSIONS:
				self.append(
					"submissions", {"round_type": "All Rounds", "document_type": doc_type, "required": 1}
				)

	def validate(self):
		validate_bachelor(self.curriculum)
		if round((self.advisor_weight or 0) + (self.peer_weight or 0) + (self.self_weight or 0), 6) != 100:
			frappe.throw(_("Advisor, Peer and Self Weight must add up to 100%."))
		if not 1 <= (self.complexity_min_criteria or 0) <= 7:
			frappe.throw(_("Minimum Criteria Met must be 1 to 7."))

		numbers = set()
		for clo in self.clos:
			if clo.clo_number in numbers:
				frappe.throw(_("CLO {0} is listed twice.").format(clo.clo_number))
			numbers.add(clo.clo_number)
			if clo.pi and frappe.db.get_value("TABEE PI", clo.pi, "curriculum") != self.curriculum:
				frappe.throw(
					_("CLO {0}: PI {1} is not in curriculum {2}.").format(
						clo.clo_number, clo.pi, self.curriculum
					)
				)

		pairs, assessed = set(), set()
		for row in self.clo_assessments:
			if row.clo_number not in numbers:
				frappe.throw(
					_("CLO Assessment row {0}: CLO {1} is not in the CLO table.").format(
						row.idx, row.clo_number
					)
				)
			if (row.clo_number, row.round_type) in pairs:
				frappe.throw(
					_("CLO Assessment row {0}: CLO {1} in {2} is listed twice.").format(
						row.idx, row.clo_number, row.round_type
					)
				)
			pairs.add((row.clo_number, row.round_type))
			if not any(row.get(t) for t in EVALUATOR_TICKS):
				frappe.throw(_("CLO Assessment row {0}: tick at least one evaluator.").format(row.idx))
			assessed.add(row.clo_number)
		missing = sorted(numbers - assessed)
		if missing:
			frappe.msgprint(
				_("CLO {0} is not assessed in any round yet.").format(", ".join(map(str, missing))),
				indicator="orange",
				alert=True,
			)

		for f in self.ie_fields:
			if f.field_type == "Number" and (f.max_value or 0) <= (f.min_value or 0):
				frappe.throw(_("IE-Project row {0}: Max must be greater than Min.").format(f.idx))

		self._check_rubrics()

	def _check_rubrics(self):
		"""Set each row's rubric status. An override must be complete; missing rubrics only warn here
		(creating a round refuses them)."""
		clos = {c.clo_number: c for c in self.clos}
		for c in self.clos:
			c.rubric_status = (
				"Complete" if rubric.is_complete(c) else "Partial" if rubric.has_any(c) else "Missing"
			)
		missing = []
		for a in self.clo_assessments:
			if rubric.has_any(a):
				if not rubric.is_complete(a):
					frappe.throw(
						_(
							"CLO Assessment row {0} (CLO {1}, {2}): the override rubric needs every level 0 to 4 "
							"in Thai or English. Clear it to use the CLO's rubric."
						).format(a.idx, a.clo_number, a.round_type)
					)
				a.rubric_status = "Override"
			elif a.clo_number in clos and rubric.is_complete(clos[a.clo_number]):
				a.rubric_status = "Generic"
			else:
				a.rubric_status = "Missing"
				missing.append(f"CLO {a.clo_number} ({a.round_type})")
		if missing:
			frappe.msgprint(
				_("No complete rubric yet for {0}. Rounds cannot be created until they have one.").format(
					", ".join(missing)
				),
				indicator="orange",
				alert=True,
			)

	def clo_assessments_for(self, round_type: str) -> list:
		return [r for r in self.clo_assessments if r.round_type == round_type]

	def fields_for(self, round_type: str) -> list:
		return [f for f in self.ie_fields if f.round_type in ("All Rounds", round_type)]

	@frappe.whitelist()
	def fill_portfolio(self, portfolio: str) -> None:
		"""Copy the CLOs into a capstone portfolio, with one assessment plan row "Capstone Tools, 100%,
		all CLOs". The portfolio must be in Syllabus Draft."""
		p = frappe.get_doc("TABEE Course Portfolio", portfolio)
		if (p.course, p.curriculum, p.academic_year) != (self.course, self.curriculum, self.academic_year):
			frappe.throw(
				_("Portfolio {0} is not for {1} {2} {3}.").format(
					p.name, self.course, self.curriculum, self.academic_year
				)
			)
		if p.status != "Syllabus Draft":
			frappe.throw(_("The portfolio is past Syllabus Draft. Use Reopen Syllabus first."))
		if not self.clos:
			frappe.throw(_("The plan has no CLOs."))
		ensure_capstone_tool()
		p.set(
			"clos",
			[
				{"clo_number": c.clo_number, "pi": c.pi, "clo_th": c.clo_th, "clo_en": c.clo_en}
				for c in self.clos
			],
		)
		# the generic rubric goes into CLOs whose portfolio rubric is still empty; nothing is overwritten
		filled = {r.clo_number for r in p.rubric if any(r.get(f"level_{i}") for i in rubric.LEVELS)}
		existing = {r.clo_number: r for r in p.rubric}
		for c in self.clos:
			if c.clo_number in filled or not rubric.has_any(c):
				continue
			row = existing.get(c.clo_number) or p.append("rubric", {"clo_number": c.clo_number})
			for i in rubric.LEVELS:
				row.set(f"level_{i}", rubric.portfolio_text(c, i))
		p.set(
			"assessment_plan",
			[
				{
					"assessment_tool": CAPSTONE_TOOL,
					"percentage": 100,
					"clo_numbers": ", ".join(str(c.clo_number) for c in self.clos),
				}
			],
		)
		p.save()


def ensure_capstone_tool() -> None:
	if not frappe.db.exists("Assessment Tool", CAPSTONE_TOOL):
		frappe.get_doc({"doctype": "Assessment Tool", "assessment_tool": CAPSTONE_TOOL}).insert(
			ignore_permissions=True
		)


def get_plan(curriculum: str, academic_year: str, *, required: bool = True):
	name = frappe.db.exists("Capstone Plan", {"curriculum": curriculum, "academic_year": academic_year})
	if not name:
		if required:
			frappe.throw(_("There is no Capstone Plan for {0} {1}.").format(curriculum, academic_year))
		return None
	return frappe.get_doc("Capstone Plan", name)


@frappe.whitelist()
def copy_to_year(plan: str, academic_year: str) -> str:
	frappe.only_for(["EDU Manager", "System Manager"])
	new = frappe.copy_doc(frappe.get_doc("Capstone Plan", plan))
	new.academic_year = academic_year
	new.insert()
	return new.name
