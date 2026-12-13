# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import re

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.tabee.utils import (
	faculty_name,
	faculty_user,
	is_manager,
	pass_rules,
	pi_sort_key,
	summarize_counts,
)

DRAFT_STATES = ("Syllabus Draft", "Results Draft")
SYLLABUS_TABLES = {
	"clos": ("clo_number", "pi", "clo_th", "clo_en", "assessment_tool", "assessment_item", "level_note"),
	"assessment_plan": ("assessment_tool", "percentage", "clo_numbers"),
	"rubric": ("clo_number", "level_0", "level_1", "level_2", "level_3", "level_4"),
}


def _pi_rows(doc):
	return sorted((r.clo_number, r.pi) for r in doc.clos if r.pi)


def _rows(doc, table, fields):
	return [tuple(row.get(f) for f in fields) for row in doc.get(table) or []]


class TABEECoursePortfolio(Document):
	def validate(self):
		self._check_edit_rights()
		self._validate_lecturers()
		self._validate_sections()
		self._validate_clos()
		self._validate_references()
		self._validate_assessment_plan()
		self._compute_results()

	# --- who may change what -------------------------------------------------------------------
	def _check_edit_rights(self):
		"""Faculty edit only in a draft stage; the CLO-PI slots are the committee's; a submitted
		syllabus stays fixed while results are entered. Staff (and system updates) are not limited."""
		if is_manager() or self.flags.system_update or self.is_new():
			return
		before = self.get_doc_before_save()
		if not before:
			return
		if before.status not in DRAFT_STATES:
			frappe.throw(_("This portfolio is {0}; ask the staff to reopen it.").format(before.status))
		if _pi_rows(self) != _pi_rows(before):
			frappe.throw(
				_(
					"CLOs with a PI are set by the TABEE committee: their numbers cannot change and they cannot be removed."
				)
			)
		if before.status == "Results Draft":
			for table, fields in SYLLABUS_TABLES.items():
				if _rows(self, table, fields) != _rows(before, table, fields):
					frappe.throw(
						_("The syllabus is submitted; its CLOs, assessment plan and rubric are fixed.")
					)
		counts = ("clo_number", "source", "count_0", "count_1", "count_2", "count_3", "count_4")
		if _rows(self, "clo_results", counts) != _rows(before, "clo_results", counts):
			frappe.throw(_("CLO result counts are entered by the staff or come from score collections."))

	def is_coordinator(self, user=None) -> bool:
		user = user or frappe.session.user
		return any(r.is_coordinator and r.user == user for r in self.lecturers)

	# --- checks ------------------------------------------------------------------------------------
	def _validate_lecturers(self):
		seen = set()
		for row in self.lecturers:
			if row.faculty in seen:
				frappe.throw(_("Lecturer {0} is listed twice.").format(row.faculty))
			seen.add(row.faculty)
			row.faculty_name = faculty_name(row.faculty)
			row.user = faculty_user(row.faculty)
		if sum(1 for r in self.lecturers if r.is_coordinator) > 1:
			frappe.throw(_("Mark only one lecturer as coordinator."))

	def _validate_sections(self):
		for row in self.sections:
			other = frappe.db.sql(
				"""select p.name from `tabTABEE Course Portfolio` p
				join `tabSection Link` s on s.parent = p.name and s.parenttype = 'TABEE Course Portfolio'
				where p.course = %s and p.academic_year = %s and p.semester = %s and s.section = %s
				and p.name != %s limit 1""",
				(self.course, self.academic_year, self.semester, row.section, self.name or ""),
			)
			if other:
				frappe.throw(_("Section {0} is already in portfolio {1}.").format(row.section, other[0][0]))

	def _validate_clos(self):
		numbers, pis = set(), set()
		for row in self.clos:
			if not row.clo_number or row.clo_number < 1:
				frappe.throw(_("Row {0}: enter a CLO number.").format(row.idx))
			if row.clo_number in numbers:
				frappe.throw(_("CLO {0} appears twice.").format(row.clo_number))
			numbers.add(row.clo_number)
			if not row.pi:
				row.pi_description = None
				continue
			pi = frappe.db.get_value("TABEE PI", row.pi, ["curriculum", "description_th"], as_dict=True)
			if not pi or pi.curriculum != self.curriculum:
				frappe.throw(
					_("CLO {0}: PI {1} belongs to another curriculum.").format(row.clo_number, row.pi)
				)
			if row.pi in pis:
				frappe.throw(_("PI {0} has more than one CLO; each PI has exactly one.").format(row.pi))
			pis.add(row.pi)
			row.pi_description = pi.description_th

	def _validate_references(self):
		numbers = {r.clo_number for r in self.clos}
		for table, label in (
			("rubric", _("Rubric")),
			("clo_results", _("CLO Results")),
			("evidence", _("Evidence")),
		):
			seen = set()
			for row in self.get(table):
				if not row.clo_number and table == "evidence":
					continue
				if row.clo_number not in numbers:
					frappe.throw(_("{0}: CLO {1} is not in the CLO table.").format(label, row.clo_number))
				if table != "evidence" and row.clo_number in seen:
					frappe.throw(_("{0}: CLO {1} appears twice.").format(label, row.clo_number))
				seen.add(row.clo_number)

	def _validate_assessment_plan(self):
		numbers = {r.clo_number for r in self.clos}
		for row in self.assessment_plan:
			listed = [int(n) for n in re.findall(r"\d+", row.clo_numbers or "")]
			missing = [n for n in listed if n not in numbers]
			if missing:
				frappe.throw(
					_("Assessment Plan row {0}: CLO {1} does not exist.").format(
						row.idx, ", ".join(map(str, missing))
					)
				)
			row.clo_numbers = ",".join(map(str, listed))
		if sum(r.percentage or 0 for r in self.assessment_plan) > 100.0001:
			frappe.throw(_("The Assessment Plan adds up to more than 100%."))

	def _compute_results(self):
		if not self.clo_results:
			return
		pass_level, pass_rate = pass_rules(self.curriculum, self.academic_year)
		for row in self.clo_results:
			counts = [row.get(f"count_{i}") or 0 for i in range(5)]
			if any(c < 0 for c in counts):
				frappe.throw(_("CLO {0}: counts cannot be negative.").format(row.clo_number))
			row.update(summarize_counts(counts, pass_level, pass_rate))

	# --- stages ------------------------------------------------------------------------------------
	def _require(self, *, coordinator=False):
		if is_manager() or (coordinator and self.is_coordinator()):
			return
		frappe.throw(
			_("Only the course coordinator or staff can do this.")
			if coordinator
			else _("Only staff can do this."),
			frappe.PermissionError,
		)

	def _move(self, from_states, to_state):
		if self.status not in from_states:
			frappe.throw(_("This portfolio is {0}.").format(self.status))
		self.status = to_state
		self.flags.system_update = True
		self.save(ignore_permissions=True)
		self.add_comment("Info", _("Status changed to {0}").format(to_state))

	@frappe.whitelist()
	def submit_syllabus(self):
		self._require(coordinator=True)
		problems = []
		if not any(r.is_coordinator for r in self.lecturers):
			problems.append(_("no course coordinator"))
		if not self.clos:
			problems.append(_("no CLOs"))
		rubric = {r.clo_number: r for r in self.rubric}
		for clo in self.clos:
			if not (clo.clo_th or clo.clo_en):
				problems.append(_("CLO {0} has no wording").format(clo.clo_number))
			if not clo.assessment_tool:
				problems.append(_("CLO {0} has no assessment tool").format(clo.clo_number))
			r = rubric.get(clo.clo_number)
			if not r or not all(r.get(f"level_{i}") for i in range(5)):
				problems.append(_("CLO {0} needs rubric levels 0-4").format(clo.clo_number))
		if self.assessment_plan and abs(sum(r.percentage or 0 for r in self.assessment_plan) - 100) > 0.0001:
			problems.append(_("the assessment plan does not add up to 100%"))
		if problems:
			frappe.throw(_("Cannot submit the syllabus: {0}.").format("; ".join(problems)))
		self._move(("Syllabus Draft",), "Syllabus Submitted")

	@frappe.whitelist()
	def open_results(self):
		self._require()
		self._move(("Syllabus Submitted",), "Results Draft")

	@frappe.whitelist()
	def submit_results(self):
		self._require(coordinator=True)
		problems = []
		results = {r.clo_number: r for r in self.clo_results}
		for clo in self.clos:
			r = results.get(clo.clo_number)
			if not r or not r.total:
				problems.append(_("CLO {0} has no result").format(clo.clo_number))
			elif not r.passed and not (r.discussion or "").strip():
				problems.append(
					_("CLO {0} is below the pass rate and needs a discussion").format(clo.clo_number)
				)
		if problems:
			frappe.throw(_("Cannot submit the results: {0}.").format("; ".join(problems)))
		self._move(("Results Draft",), "Results Submitted")

	@frappe.whitelist()
	def approve(self):
		self._require()
		self._move(("Results Submitted",), "Approved")

	@frappe.whitelist()
	def reopen(self):
		self._require()
		target = {
			"Syllabus Submitted": "Syllabus Draft",
			"Results Submitted": "Results Draft",
			"Approved": "Results Draft",
		}.get(self.status)
		if not target:
			frappe.throw(_("This portfolio is already open for editing."))
		self._move((self.status,), target)

	def on_trash(self):
		if frappe.db.exists("TABEE Score Collection", {"portfolio": self.name, "docstatus": 1}):
			frappe.throw(_("Cancel this portfolio's submitted score collections first."))


@frappe.whitelist()
def create_portfolios(curriculum: str, academic_year: str, semester: str, courses: list | str) -> list[str]:
	"""Create empty portfolios for courses (any curriculum), skipping ones that exist.

	Courses in the curriculum's PI Assignment for the year get one CLO slot per assigned PI.
	"""
	frappe.only_for(["EDU Manager", "System Manager"])
	if isinstance(courses, str):
		courses = frappe.parse_json(courses)
	assignment = frappe.db.exists(
		"TABEE PI Assignment", {"curriculum": curriculum, "academic_year": academic_year}
	)
	pis_by_course = {}
	if assignment:
		for row in frappe.get_doc("TABEE PI Assignment", assignment).assignments:
			pis_by_course.setdefault(row.course, []).append(row.pi)
	created = []
	for course in courses:
		key = {
			"course": course,
			"curriculum": curriculum,
			"academic_year": academic_year,
			"semester": semester,
		}
		if frappe.db.exists("TABEE Course Portfolio", key):
			continue
		doc = frappe.get_doc({"doctype": "TABEE Course Portfolio", **key})
		pis = pis_by_course.get(course)
		if pis:
			doc.pi_assignment = assignment
			for i, pi in enumerate(sorted(pis, key=pi_sort_key), start=1):
				doc.append("clos", {"clo_number": i, "pi": pi})
		doc.insert()
		created.append(doc.name)
	return created
