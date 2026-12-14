# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import json
import re

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.tabee.analysis import pi_label
from ie_edu.tabee.utils import (
	faculty_name,
	faculty_user,
	is_manager,
	pass_rules,
	pi_sort_key,
	summarize_counts,
)

DRAFT_STATES = ("Syllabus Draft", "Results Draft")
CLOSED_STATES = ("Results Submitted", "Approved")
CLO_FIELDS = ("clo_number", "pi", "clo_th", "clo_en")
PLAN_FIELDS = ("assessment_tool", "percentage", "clo_numbers")
LECTURER_FIELDS = ("faculty", "is_coordinator")


def _pi_rows(doc):
	return sorted((r.clo_number, r.pi) for r in doc.clos if r.pi)


def _rows(doc, table, fields):
	return [tuple(row.get(f) for f in fields) for row in doc.get(table) or []]


class TABEECoursePortfolio(Document):
	def validate(self):
		self.course_name = self.course_name or frappe.db.get_value("Course", self.course, "course_name_en")
		self.title = f"{self.course} {self.course_name or ''}".strip()
		self._check_edit_rights()
		self._link_assignment()
		self._validate_lecturers()
		self._validate_sections()
		self._validate_clos()
		self._validate_references()
		self._validate_assessment_plan()
		self._compute_results()
		self._sync_evidence_checks()
		self._compute_progress()
		if not self.flags.system_update and (unplanned := self._unplanned_tools()):
			frappe.msgprint(
				_("Saved, but results cannot be submitted until this is fixed: {0}.").format(
					"; ".join(unplanned)
				),
				title=_("Assessment Plan Mismatch"),
				indicator="orange",
			)
		if not self.flags.system_update and self.status not in CLOSED_STATES:
			if mapping := self._mapping_problems():
				frappe.msgprint(
					_("Saved, but no stage can be submitted until this is fixed: {0}.").format(
						"; ".join(mapping)
					)
					+ "<br><br>"
					+ _("To use a different mapping, remove the PI Assignment from this portfolio."),
					title=_("PI Assignment Mismatch"),
					indicator="orange",
				)

	# --- completeness ------------------------------------------------------------------------------
	def _sync_evidence_checks(self):
		"""One checklist row per CLO with a PI, once results are open. Rows for CLOs that lost their PI
		are dropped unless something was ticked. Stamps who ticked and when."""
		if self.status == "Syllabus Draft" and not self.evidence_checks:
			return
		pis = {r.clo_number: r.pi for r in self.clos if r.pi}
		before = self.get_doc_before_save() if not self.is_new() else None
		old = {r.clo_number: r for r in (before.evidence_checks if before else [])}
		rows = []
		for row in self.evidence_checks:
			if row.clo_number in pis or row.high or row.mid or row.low:
				row.pi = pis.get(row.clo_number)
				rows.append(row)
		present = {r.clo_number for r in rows}
		for number in sorted(set(pis) - present):
			rows.append(self.append("evidence_checks", {"clo_number": number, "pi": pis[number]}))
		rows.sort(key=lambda r: r.clo_number)
		self.set("evidence_checks", rows)
		for i, row in enumerate(self.evidence_checks, start=1):
			row.idx = i
			prev = old.get(row.clo_number)
			ticks = (row.high, row.mid, row.low)
			if not prev or ticks != (prev.high, prev.mid, prev.low):
				if any(ticks):
					row.checked_by, row.checked_on = frappe.session.user, frappe.utils.now_datetime()

	def missing_items(self) -> list[str]:
		"""What keeps this portfolio from being complete, for the form and the report."""
		results = {r.clo_number: r for r in self.clo_results}
		checks = {r.clo_number: r for r in self.evidence_checks}
		missing = []
		for clo in self.clos:
			r = results.get(clo.clo_number)
			if not r or not r.total:
				missing.append(_("CLO {0}: no result").format(clo.clo_number))
			if clo.pi:
				c = checks.get(clo.clo_number)
				levels = [
					label
					for field, label in (("high", _("high")), ("mid", _("mid")), ("low", _("low")))
					if not (c and c.get(field))
				]
				if levels:
					missing.append(_("CLO {0}: {1} samples").format(clo.clo_number, ", ".join(levels)))
		return missing

	def _compute_progress(self):
		results = {r.clo_number for r in self.clo_results if r.total}
		checks = {r.clo_number for r in self.evidence_checks if r.high and r.mid and r.low}
		pi_clos = [r.clo_number for r in self.clos if r.pi]
		scored = sum(1 for r in self.clos if r.clo_number in results)
		evidenced = sum(1 for n in pi_clos if n in checks)
		self.scores_progress = f"{scored} / {len(self.clos)}"
		self.evidence_progress = f"{evidenced} / {len(pi_clos)}"
		self.is_complete = int(bool(self.clos) and scored == len(self.clos) and evidenced == len(pi_clos))

	# --- PI Assignment -----------------------------------------------------------------------------
	def _assigned_pis(self) -> set[str] | None:
		"""PIs the linked assignment gives this course, or None when the course is not in it."""
		pis = frappe.get_all(
			"TABEE PI Assignment Course",
			{"parent": self.pi_assignment, "parenttype": "TABEE PI Assignment", "course": self.course},
			pluck="pi",
		)
		return set(pis) or None

	def _link_assignment(self):
		"""Link the year's assignment to a new portfolio whose course is in it, and add a CLO slot for
		each assigned PI missing from the CLOs whenever an assignment is linked. Existing CLOs are
		never removed or changed: faculty may already have written them."""
		if self.is_new() and not self.pi_assignment:
			name = frappe.db.exists(
				"TABEE PI Assignment", {"curriculum": self.curriculum, "academic_year": self.academic_year}
			)
			if name and frappe.db.exists(
				"TABEE PI Assignment Course",
				{"parent": name, "parenttype": "TABEE PI Assignment", "course": self.course},
			):
				self.pi_assignment = name
		if not self.pi_assignment:
			return
		assignment = frappe.db.get_value(
			"TABEE PI Assignment", self.pi_assignment, ["curriculum", "academic_year"], as_dict=True
		)
		if (assignment.curriculum, assignment.academic_year) != (self.curriculum, self.academic_year):
			frappe.throw(
				_("PI Assignment {0} is for {1}, {2}; this portfolio is {3}, {4}.").format(
					self.pi_assignment,
					assignment.curriculum,
					assignment.academic_year,
					self.curriculum,
					self.academic_year,
				)
			)
		before = None if self.is_new() else self.get_doc_before_save()
		if before and before.pi_assignment == self.pi_assignment:
			return
		present = {r.pi for r in self.clos if r.pi}
		missing = (self._assigned_pis() or set()) - present
		if missing and not self.is_new() and self.status != "Syllabus Draft":
			frappe.throw(
				_("Linking this PI Assignment adds CLOs for {0}. Use Reopen Syllabus first.").format(
					", ".join(pi_label(p) for p in sorted(missing, key=pi_sort_key))
				)
			)
		next_number = max([r.clo_number or 0 for r in self.clos] or [0]) + 1
		for pi in sorted(missing, key=pi_sort_key):
			self.append("clos", {"clo_number": next_number, "pi": pi})
			next_number += 1

	def _mapping_problems(self) -> list[str]:
		"""How the CLO PIs differ from the linked assignment; empty when no assignment is linked."""
		if not self.pi_assignment:
			return []
		assigned = self._assigned_pis()
		if assigned is None:
			return [
				_(
					"course {0} is not in PI Assignment {1}; remove the PI Assignment from this portfolio"
				).format(self.course, self.pi_assignment)
			]
		problems = []
		for row in self.clos:
			if row.pi and row.pi not in assigned:
				problems.append(
					_("CLO {0}: {1} is not assigned to {2}").format(
						row.clo_number, pi_label(row.pi), self.course
					)
				)
		present = {r.pi for r in self.clos if r.pi}
		for pi in sorted(assigned - present, key=pi_sort_key):
			problems.append(_("{0} is assigned to {1} but has no CLO").format(pi_label(pi), self.course))
		return problems

	# --- who may change what -------------------------------------------------------------------
	def _check_edit_rights(self):
		"""Faculty edit only in a draft stage; the CLO-PI slots are the committee's; a submitted
		syllabus stays fixed while results are entered. Staff (and system updates) are not limited."""
		if self.flags.system_update or self.is_new():
			return
		before = self.get_doc_before_save()
		if not before:
			return
		# once the syllabus is submitted its CLOs change only through Reopen Syllabus, for staff too
		if before.status != "Syllabus Draft" and _rows(self, "clos", CLO_FIELDS) != _rows(
			before, "clos", CLO_FIELDS
		):
			frappe.throw(
				_("The syllabus is submitted; its CLOs are fixed. Use Reopen Syllabus to change them.")
			)
		if before.status not in DRAFT_STATES and _rows(self, "assessment_plan", PLAN_FIELDS) != _rows(
			before, "assessment_plan", PLAN_FIELDS
		):
			frappe.throw(_("The assessment plan can only change in Syllabus Draft or Results Draft."))
		if before.status == "Approved" and _rows(self, "lecturers", LECTURER_FIELDS) != _rows(
			before, "lecturers", LECTURER_FIELDS
		):
			frappe.throw(_("The portfolio is approved; its lecturers are fixed. Reopen it to change them."))
		if is_manager():
			return
		if before.status not in DRAFT_STATES:
			frappe.throw(_("This portfolio is {0}; ask the staff to reopen it.").format(before.status))
		if _pi_rows(self) != _pi_rows(before):
			frappe.throw(
				_(
					"CLOs with a PI are set by the TABEE committee: their numbers cannot change and they cannot be removed."
				)
			)
		counts = ("clo_number", "source", "count_0", "count_1", "count_2", "count_3", "count_4")
		if _rows(self, "clo_results", counts) != _rows(before, "clo_results", counts):
			frappe.throw(_("CLO result counts are entered by the staff or come from score collections."))

	def _planned_tools(self, clo_number) -> set[str]:
		"""Assessment tools the syllabus plan lists for a CLO."""
		return {
			row.assessment_tool
			for row in self.assessment_plan
			if str(clo_number) in (row.clo_numbers or "").replace(" ", "").split(",")
		}

	def _add_syllabus_version(self):
		clos = [[r.clo_number, r.pi or "", r.clo_th or "", r.clo_en or ""] for r in self.clos]
		self.append(
			"syllabus_versions",
			{
				"version": len(self.syllabus_versions) + 1,
				"submitted_on": frappe.utils.now_datetime(),
				"submitted_by": frappe.session.user,
				"clos_text": "\n".join(
					f"CLO {n}{f' ({pi_label(pi)})' if pi else ''}: {th or en}" for n, pi, th, en in clos
				),
				"plan_text": self.submitted_plan_text,
				"data": json.dumps({"clos": clos, "plan": self._plan_rows()}, ensure_ascii=False),
			},
		)

	def _plan_rows(self) -> list[list]:
		return sorted(
			[r.assessment_tool, round(r.percentage or 0, 4), r.clo_numbers or ""]
			for r in self.assessment_plan
		)

	def _snapshot_plan(self):
		"""Keep the plan as submitted with the syllabus, to show later changes against it."""
		rows = self._plan_rows()
		self.submitted_plan = json.dumps(rows, ensure_ascii=False)
		self.submitted_plan_text = "\n".join(f"{tool}: {pct:g}% (CLO {clos})" for tool, pct, clos in rows)

	def _plan_differs(self) -> bool:
		"""Whether the plan differs from the one kept when the syllabus was last submitted."""
		return bool(self.submitted_plan) and json.loads(self.submitted_plan) != self._plan_rows()

	def _plan_problems(self) -> list[str]:
		problems = [
			_("CLO {0} is not in the assessment plan").format(clo.clo_number)
			for clo in self.clos
			if not self._planned_tools(clo.clo_number)
		]
		if abs(sum(r.percentage or 0 for r in self.assessment_plan) - 100) > 0.0001:
			problems.append(_("the assessment plan does not add up to 100%"))
		return problems

	def _unplanned_tools(self) -> list[str]:
		"""CLO results measured by an exam or assignment the assessment plan does not list for that CLO."""
		return [
			_("CLO {0} is measured by {1}, but the assessment plan lists {2} for it").format(
				r.clo_number,
				r.assessment_tool,
				", ".join(sorted(self._planned_tools(r.clo_number))) or _("nothing"),
			)
			for r in self.clo_results
			if r.assessment_tool and r.assessment_tool not in self._planned_tools(r.clo_number)
		]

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
		coordinators = sum(1 for r in self.lecturers if r.is_coordinator)
		if coordinators > 1:
			frappe.throw(_("Mark only one lecturer as coordinator."))
		# once the syllabus is in, someone other than staff must always be able to submit
		if not coordinators and self.status != "Syllabus Draft" and not self.flags.system_update:
			frappe.throw(
				_("The syllabus is submitted, so this portfolio needs a coordinator. Mark one lecturer.")
			)

	def _validate_sections(self):
		seen = set()
		for row in self.sections:
			if row.section in seen:
				frappe.throw(_("Section {0} is listed twice.").format(row.section))
			seen.add(row.section)

	def sync_sections(self):
		"""Rebuild the section list from submitted score collections (distinct students per section).
		Manual rows for sections the collections do not cover are kept."""
		counted = dict(
			frappe.db.sql(
				"""select r.section, count(distinct r.student)
				from `tabTABEE Score Collection Row` r
				join `tabTABEE Score Collection` sc on sc.name = r.parent
				where sc.portfolio = %s and sc.docstatus = 1 and ifnull(r.section, '') != ''
				group by r.section""",
				self.name,
			)
		)
		manual = [r for r in self.sections if r.source != "Score Collection" and r.section not in counted]
		self.set("sections", [])
		for section in sorted(counted):
			self.append(
				"sections", {"section": section, "students": counted[section], "source": "Score Collection"}
			)
		for row in sorted(manual, key=lambda r: r.section):
			self.append("sections", {"section": row.section, "students": row.students, "source": "Manual"})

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
		):
			seen = set()
			for row in self.get(table):
				if row.clo_number not in numbers:
					frappe.throw(_("{0}: CLO {1} is not in the CLO table.").format(label, row.clo_number))
				if row.clo_number in seen:
					frappe.throw(_("{0}: CLO {1} appears twice.").format(label, row.clo_number))
				seen.add(row.clo_number)

		for row in self.evidence:
			listed = [int(n) for n in re.findall(r"\d+", row.clo_numbers or "")]
			missing = [n for n in listed if n not in numbers]
			if missing:
				frappe.throw(
					_("Evidence row {0}: CLO {1} is not in the CLO table.").format(
						row.idx, ", ".join(map(str, missing))
					)
				)
			row.clo_numbers = ", ".join(map(str, listed))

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
		for clo in self.clos:
			if not (clo.clo_th or clo.clo_en):
				problems.append(_("CLO {0} has no wording").format(clo.clo_number))
		problems += self._plan_problems()
		problems += self._mapping_problems()
		if problems:
			frappe.throw(_("Cannot submit the syllabus: {0}.").format("; ".join(problems)))
		self._snapshot_plan()
		self._add_syllabus_version()
		self._move(("Syllabus Draft",), "Syllabus Submitted")

	@frappe.whitelist()
	def open_results(self):
		self._require()
		present = {r.clo_number for r in self.clo_results}
		for clo in self.clos:
			if clo.clo_number not in present:
				self.append("clo_results", {"clo_number": clo.clo_number})
		self.clo_results.sort(key=lambda r: r.clo_number)
		for i, row in enumerate(self.clo_results, start=1):
			row.idx = i
		self._move(("Syllabus Submitted",), "Results Draft")

	def _capstone_problems(self) -> list[str]:
		from ie_edu.capstone import scoring

		if not scoring.portfolio_is_capstone(self):
			return []
		pending = scoring.pending_students(self)
		if pending:
			return [_("{0} capstone students have not passed every round yet").format(len(pending))]
		return []

	@frappe.whitelist()
	def compute_capstone_scores(self) -> dict:
		"""Staff: recompute the capstone Score Collections from the passed rounds."""
		from ie_edu.capstone import scoring

		if not is_manager():
			frappe.throw(_("Only staff can compute capstone scores."), frappe.PermissionError)
		return scoring.write_score_collections(self.name)

	@frappe.whitelist()
	def is_capstone(self) -> bool:
		from ie_edu.capstone import scoring

		return scoring.portfolio_is_capstone(self)

	@frappe.whitelist()
	def submit_results(self):
		self._require(coordinator=True)
		problems = []
		results = {r.clo_number: r for r in self.clo_results}
		for clo in self.clos:
			r = results.get(clo.clo_number)
			if not r or not r.total:
				problems.append(_("CLO {0} has no result").format(clo.clo_number))
				continue
			if not (r.assessment_tool and (r.assessment_item or "").strip()):
				problems.append(
					_("CLO {0} needs the exam or assignment and the question number").format(clo.clo_number)
				)
			if not r.passed and not (r.discussion or "").strip():
				problems.append(
					_("CLO {0} is below the pass rate and needs a discussion").format(clo.clo_number)
				)
		rubric = {r.clo_number: r for r in self.rubric}
		for clo in self.clos:
			r = rubric.get(clo.clo_number)
			if not r or not all((r.get(f"level_{i}") or "").strip() for i in range(5)):
				problems.append(_("CLO {0} needs rubric levels 0-4").format(clo.clo_number))
		problems += self._plan_problems()
		problems += self._mapping_problems()
		problems += self._unplanned_tools()
		if self._plan_differs() and not (self.plan_change_note or "").strip():
			problems.append(
				_("the assessment plan changed since the syllabus was submitted; give the reason")
			)
		problems += self._capstone_problems()
		if problems:
			frappe.throw(_("Cannot submit the results: {0}.").format("; ".join(problems)))
		self._move(("Results Draft",), "Results Submitted")

	@frappe.whitelist()
	def approve(self):
		self._require()
		if not self.is_complete:
			frappe.throw(_("Cannot approve: {0}.").format("; ".join(self.missing_items())))
		self._move(("Results Submitted",), "Approved")

	@frappe.whitelist()
	def reopen_syllabus(self):
		"""Send the portfolio back to Syllabus Draft to change CLOs, keeping everything entered so far
		(results and score collections included). Each resubmission is kept as a new version."""
		self._require()
		self._move(("Syllabus Submitted", "Results Draft"), "Syllabus Draft")

	@frappe.whitelist()
	def reopen(self):
		self._require()
		target = {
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
		# linking the year's assignment and its CLO slots happens in validate
		doc = frappe.get_doc({"doctype": "TABEE Course Portfolio", **key})
		doc.insert()
		created.append(doc.name)
	return created
