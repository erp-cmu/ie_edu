# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import json
import re

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.academics import course_results, rubric
from ie_edu.tabee.analysis import pi_label
from ie_edu.tabee.utils import (
	faculty_name,
	faculty_user,
	is_manager,
	pass_rules,
	pi_sort_key,
	summarize_counts,
	to_whole_level,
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
		if self.is_new() and not self.flags.no_prefill:
			self._prefill_from_last()
		self._validate_lecturers()
		self._validate_clos()
		self._validate_references()
		self._validate_assessment_plan()
		self._validate_university_form()
		self._set_clo_counts()
		self._compute_results()
		self._sync_evidence_checks()
		self._compute_progress()
		if not self.flags.system_update and (unplanned := self._unplanned_tools()):
			frappe.msgprint(
				_("Saved. Please check: {0}.").format("; ".join(unplanned)),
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

	def _prefill_from_last(self):
		"""A new portfolio starts from the latest earlier one of the same course and curriculum: the
		university-form content, the assessment plan, the CLO wording and rubric of CLOs with the same PI,
		and the faculty's own CLOs (no PI) when this one has none yet. Only empty parts are filled;
		results never are."""
		term = (str(self.academic_year), str(self.semester))
		earlier = [
			p
			for p in frappe.get_all(
				"TABEE Course Portfolio",
				{"course": self.course, "curriculum": self.curriculum, "name": ["!=", self.name or ""]},
				["name", "academic_year", "semester"],
			)
			if (str(p.academic_year), str(p.semester)) < term
		]
		if not earlier:
			return
		last = max(earlier, key=lambda p: (str(p.academic_year), str(p.semester)))
		prev = frappe.get_doc("TABEE Course Portfolio", last.name)
		for field in ("venues", "references_main", "references_recommended", "grading_policy"):
			if not self.get(field):
				self.set(field, prev.get(field))
		for table, fields in (
			("schedule", ("week", "topic", "lecture_hours", "lab_hours", "note")),
			("grade_floors", ("grade", "min_total")),
		):
			if not self.get(table):
				self.set(table, [{f: r.get(f) for f in fields} for r in prev.get(table)])
		by_pi = {c.pi: c for c in prev.clos if c.pi}
		number_of = {}
		for clo in self.clos:
			old = by_pi.get(clo.pi)
			if not old:
				continue
			number_of[old.clo_number] = clo.clo_number
			if not (clo.clo_th or clo.clo_en):
				clo.clo_th, clo.clo_en = old.clo_th, old.clo_en
		if not any(not c.pi for c in self.clos):
			last_number = max((c.clo_number for c in self.clos), default=0)
			for old in sorted((c for c in prev.clos if not c.pi), key=lambda c: c.clo_number):
				last_number += 1
				number_of[old.clo_number] = last_number
				self.append("clos", {"clo_number": last_number, "clo_th": old.clo_th, "clo_en": old.clo_en})
		if not self.assessment_plan:
			for r in prev.assessment_plan:
				listed = [int(n) for n in re.findall(r"\d+", r.clo_numbers or "")]
				self.append(
					"assessment_plan",
					{
						"assessment_tool": r.assessment_tool,
						"percentage": r.percentage,
						"note": r.note,
						# CLOs follow their PI (or their place, without a PI) to the new numbers; CLOs
						# without a match are dropped
						"clo_numbers": ",".join(str(number_of[n]) for n in listed if n in number_of),
					},
				)
		if not self.rubric:
			for r in prev.rubric:
				if r.clo_number in number_of:
					self.append("rubric", {"clo_number": number_of[r.clo_number], **rubric.values(r)})
		self.flags.prefilled_from = prev.name

	# --- CLO numbers ------------------------------------------------------------------------------
	def set_faculty_clos(self, rows: list[dict]):
		"""CLO changes from the faculty form: the wording of every CLO, and the faculty's own CLOs (no PI)
		added or removed; CLOs with a PI come from the committee and cannot be removed. Rows carry the
		numbers the page used: existing CLOs keep theirs, new ones (`new`) a number above every existing
		one. The CLOs are then numbered 1..n again, and the plan, rubric and results follow."""
		current = {c.clo_number: c for c in self.clos}
		incoming = {}
		for r in rows or []:
			n = frappe.utils.cint(r.get("clo_number"))
			if n <= 0 or n in incoming:
				frappe.throw(_("Each CLO needs its own number."))
			if bool(r.get("new")) == (n in current):
				frappe.throw(_("The CLOs changed since this page was opened; please reload it."))
			incoming[n] = r
		for n, clo in current.items():
			if clo.pi and n not in incoming:
				frappe.throw(
					_("CLO {0} ({1}) is set by the TABEE committee and cannot be removed.").format(
						n, pi_label(clo.pi)
					)
				)
		kept = [n for n in sorted(incoming) if n in current]
		added = [n for n in sorted(incoming) if n not in current]
		mapping = {n: i for i, n in enumerate(kept + added, start=1)}
		for n in kept:
			current[n].clo_th, current[n].clo_en = incoming[n].get("clo_th"), incoming[n].get("clo_en")
		self.set("clos", [current[n] for n in kept])
		for n in added:
			self.append(
				"clos",
				{"clo_number": n, "clo_th": incoming[n].get("clo_th"), "clo_en": incoming[n].get("clo_en")},
			)
		self._renumber_clos(mapping)

	def _renumber_clos(self, mapping: dict[int, int]):
		"""Move every CLO reference to its new number; references to numbers not in `mapping` (removed
		CLOs) are dropped. The submitted syllabus versions keep the numbers they had."""
		for clo in self.clos:
			clo.clo_number = mapping[clo.clo_number]
		for row in self.assessment_plan:
			listed = [int(n) for n in re.findall(r"\d+", row.clo_numbers or "")]
			row.clo_numbers = ",".join(str(mapping[n]) for n in listed if n in mapping)
		for table in ("rubric", "clo_results", "evidence_checks"):
			rows = [r for r in self.get(table) if r.clo_number in mapping]
			for r in rows:
				r.clo_number = mapping[r.clo_number]
			self.set(table, rows)
		for r in self.clo_levels:
			if r.outcome_levels:
				levels = course_results.read_levels(r.outcome_levels)
				moved = {mapping[n]: v for n, v in levels.items() if n in mapping}
				r.outcome_levels = course_results.write_levels(moved)
		for table in ("clos", "rubric", "clo_results", "evidence_checks"):
			rows = sorted(self.get(table), key=lambda r: r.clo_number)
			for i, r in enumerate(rows, start=1):
				r.idx = i
			self.set(table, rows)

	def after_insert(self):
		if self.flags.prefilled_from:
			self.add_comment("Info", _("Started from {0}").format(self.flags.prefilled_from))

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
		syllabus stays fixed while results are entered. Staff (and system updates) are not limited, except
		through a faculty link, which always gets the faculty rules."""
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
		if is_manager() and not self.flags.link_lecturer:
			return
		if before.status not in DRAFT_STATES:
			frappe.throw(_("This portfolio is {0}; ask the staff to reopen it.").format(before.status))
		if _pi_rows(self) != _pi_rows(before):
			frappe.throw(
				_(
					"CLOs with a PI are set by the TABEE committee: their numbers cannot change and they cannot be removed."
				)
			)
		# faculty type the counts of CLOs without pasted levels; the capstone course's come from scoring
		counts = ("clo_number", "source", "count_0", "count_1", "count_2", "count_3", "count_4")
		if self.is_capstone() and _rows(self, "clo_results", counts) != _rows(before, "clo_results", counts):
			frappe.throw(_("The capstone course's CLO counts come from capstone scoring."))

	def _planned_tools(self, clo_number) -> set[str]:
		"""Assessment tools the syllabus plan lists for a CLO."""
		return {
			row.assessment_tool
			for row in self.assessment_plan
			if str(clo_number) in (row.clo_numbers or "").replace(" ", "").split(",")
		}

	def _add_syllabus_version(self):
		self.append(
			"syllabus_versions",
			{
				"version": len(self.syllabus_versions) + 1,
				"submitted_on": frappe.utils.now_datetime(),
				# through a faculty link: the lecturer's user (blank if they have none), not the browser's
				"submitted_by": self.flags.link_lecturer.user
				if self.flags.link_lecturer
				else frappe.session.user,
				"snapshot": json.dumps(self.syllabus_snapshot(), ensure_ascii=False, indent=1),
			},
		)

	def syllabus_snapshot(self) -> dict:
		"""Syllabus 1 as it stands: the CLOs (PI and wording) and the assessment plan."""
		return {
			"clos": [
				{
					"clo": r.clo_number,
					"pi": pi_label(r.pi) if r.pi else None,
					"th": r.clo_th or None,
					"en": r.clo_en or None,
				}
				for r in self.clos
			],
			"plan": [
				{
					"tool": r.assessment_tool,
					"percent": r.percentage,
					"clos": r.clo_numbers or "",
					"note": r.note or None,
				}
				for r in self.assessment_plan
			],
		}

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

	# --- university form and pasted results --------------------------------------------------------
	def grading_type(self) -> str | None:
		return frappe.db.get_value("Course", self.course, "grading_type")

	def _validate_university_form(self):
		lecture = sum(r.lecture_hours or 0 for r in self.schedule)
		lab = sum(r.lab_hours or 0 for r in self.schedule)
		self.schedule_totals = (
			_("Lecture {0} h, lab {1} h").format(f"{lecture:g}", f"{lab:g}") if self.schedule else None
		)
		grading = self.grading_type()
		for f in self.grade_floors:
			f.grade = (f.grade or "").strip().upper()
		if problems := course_results.check_floors(self.grade_floors, grading):
			frappe.throw(_("Grade floors: {0}.").format("; ".join(problems)))
		self._validate_results(grading)

	def _lookup_students(self, rows, label: str) -> list[str]:
		"""Normalize the IDs of pasted rows and look the students up: name, non-IE (not in the Student
		list) and another curriculum. Returns what is wrong (a missing or repeated ID)."""
		ids = [re.sub(r"\s+", "", r.student or "") for r in rows]
		known = {
			s.name: s
			for s in frappe.get_all(
				"Student", {"name": ["in", ids or [""]]}, ["name", "full_name_th", "curriculum"]
			)
		}
		problems, seen = [], set()
		for row, sid in zip(rows, ids, strict=True):
			row.student = sid
			where = _("{0} row {1} ({2})").format(label, row.idx, sid or "-")
			if not sid:
				problems.append(_("{0}: no student ID").format(where))
				continue
			if sid in seen:
				problems.append(_("{0}: the ID appears twice").format(where))
			seen.add(sid)
			student = known.get(sid)
			row.non_ie = 0 if student else 1
			row.other_curriculum = int(bool(student) and student.curriculum != self.curriculum)
			row.student_name = student.full_name_th if student else None
			row.section = (str(row.section).strip() if row.section is not None else "") or None
		return problems

	def _validate_results(self, grading):
		"""Normalize the pasted grades and CLO levels, fill grades from the floors and compute the grade
		distribution and statistics. Wrong values stop the save; anything missing is only a warning."""
		allowed = course_results.grade_scale(grading)["allowed"]
		problems = self._lookup_students(self.grades, _("Grades"))
		# the database stores a blank total as 0: a stored 0 without a grade is blank, not an F
		before = None if self.is_new() else self.get_doc_before_save()
		blank = {r.name for r in (before.grades if before else []) if not r.total and not r.grade}
		for row in self.grades:
			if row.name in blank and not row.total:
				row.total = None
			where = _("Grades row {0} ({1})").format(row.idx, row.student or "-")
			if row.total is not None and not 0 <= row.total <= 100:
				problems.append(_("{0}: the total must be 0 to 100").format(where))
			row.grade = (row.grade or "").strip().upper() or course_results.grade_for(
				row.total, self.grade_floors, grading
			)
			if row.grade and row.grade not in allowed:
				problems.append(
					_("{0}: {1} is not a grade (use {2})").format(where, row.grade, ", ".join(allowed))
				)
		problems += self._lookup_students(self.clo_levels, _("CLO levels"))
		numbers = {c.clo_number for c in self.clos}
		for row in self.clo_levels:
			where = _("CLO levels row {0} ({1})").format(row.idx, row.student or "-")
			clean = {}
			for clo, value in course_results.read_levels(row.outcome_levels).items():
				if value in (None, ""):
					continue
				if clo not in numbers:
					problems.append(_("{0}: CLO {1} does not exist").format(where, clo))
					continue
				try:
					level = float(value)
				except TypeError, ValueError:
					level = -1
				if level not in (0, 1, 2, 3, 4):
					problems.append(_("{0}: CLO {1} level must be 0, 1, 2, 3 or 4").format(where, clo))
					continue
				clean[clo] = int(level)
			row.outcome_levels = course_results.write_levels(clean)
		if problems:
			frappe.throw(_("Results: {0}.").format("; ".join(problems[:20])))
		dist = course_results.distribution(self.grades, grading) if self.grades else None
		figures = course_results.stats(self.grades)
		self.grade_distribution = json.dumps(dist, ensure_ascii=False) if dist else None
		self.students_graded = figures["count"]
		self.total_mean, self.total_sd = figures["mean"], figures["sd"]
		self.total_min, self.total_max = figures["min"], figures["max"]

	# --- CLO counts ---------------------------------------------------------------------------------
	def _not_graded_ids(self) -> set[str]:
		return {r.student for r in self.grades if r.grade in course_results.NOT_GRADED}

	def _counted_level_rows(self) -> list:
		"""CLO level rows that count: IE students of this curriculum the grades do not mark W, I or V
		(a student missing from the grades counts)."""
		skip = self._not_graded_ids()
		return [r for r in self.clo_levels if not (r.non_ie or r.other_curriculum or r.student in skip)]

	def pasted_clos(self) -> set[int]:
		"""CLOs with at least one pasted level; their counts come from the paste, the others are typed."""
		if self.is_capstone():
			return set()
		numbers = {c.clo_number for c in self.clos}
		return {n for r in self.clo_levels for n in course_results.read_levels(r.outcome_levels)} & numbers

	def _set_clo_counts(self):
		"""Every save: counts of CLOs with pasted levels come from the paste (source Pasted Results); a
		CLO whose pasted levels were all removed goes back to typed counts, starting from zero. The
		capstone course's counts come from capstone scoring."""
		if self.is_capstone():
			return
		pasted = self.pasted_clos()
		counts = {n: [0] * 5 for n in pasted}
		for r in self._counted_level_rows():
			for number, level in course_results.read_levels(r.outcome_levels).items():
				if number in counts:
					counts[number][to_whole_level(level)] += 1
		rows = {r.clo_number: r for r in self.clo_results}
		for clo in self.clos:
			row = rows.get(clo.clo_number)
			if clo.clo_number in counts:
				row = row or self.append("clo_results", {"clo_number": clo.clo_number})
				row.source = "Pasted Results"
				for i, n in enumerate(counts[clo.clo_number]):
					row.set(f"count_{i}", n)
			elif row and row.source == "Pasted Results":
				row.source = "Manual"
				for i in range(5):
					row.set(f"count_{i}", 0)
		self.set("clo_results", sorted(self.clo_results, key=lambda r: r.clo_number))
		for i, r in enumerate(self.clo_results, start=1):
			r.idx = i

	# --- what keeps results from being submitted -----------------------------------------------------
	def results_blocking(self) -> list[str]:
		"""What TABEE needs before the results can be submitted: a result, the tool and question, and a
		rubric for every CLO, a discussion for a CLO below the pass rate, and the plan and PI checks."""
		problems = []
		details = {r.clo_number: r for r in self.clo_results}
		rubrics = {r.clo_number: r for r in self.rubric}
		capstone = self.is_capstone()
		for clo in self.clos:
			n = clo.clo_number
			r = details.get(n)
			if not r or not r.total:
				problems.append(
					_("CLO {0} has no result yet (Compute Capstone CLO Scores)").format(n)
					if capstone
					else _("CLO {0} has no result: paste levels or type the counts").format(n)
				)
			if not (r and r.assessment_tool and (r.assessment_item or "").strip()):
				problems.append(_("CLO {0} needs the exam or assignment and the question number").format(n))
			if r and r.total and not r.passed and not (r.discussion or "").strip():
				problems.append(_("CLO {0} is below the pass rate and needs a discussion").format(n))
			if not (rubrics.get(n) and rubric.is_complete(rubrics[n])):
				problems.append(_("CLO {0} needs rubric levels 0-4 (Thai or English)").format(n))
		problems += self._plan_problems()
		problems += self._mapping_problems()
		problems += self._capstone_problems()
		return problems

	def results_warnings(self) -> list[str]:
		"""Gaps in the university form that do not stop the submit."""
		warnings = []
		if self.grades and not self.grade_floors and self.grading_type() != "P":
			warnings.append(_("no grade floors"))
		no_grade = [r.student for r in self.grades if not r.grade]
		if no_grade:
			warnings.append(
				_("{0} students have no total or grade: {1}").format(len(no_grade), _few(no_grade))
			)
		if self.grades and self.clo_levels:
			graded = {r.student for r in self.grades}
			levelled = {r.student for r in self.clo_levels}
			if only := sorted(levelled - graded):
				warnings.append(
					_("{0} students have CLO levels but no grade: {1}").format(len(only), _few(only))
				)
			# non-IE students and those of another curriculum never count in CLOs, so need no levels
			outside = {r.student for r in self.grades if r.non_ie or r.other_curriculum}
			if only := sorted(graded - levelled - self._not_graded_ids() - outside):
				warnings.append(
					_("{0} students have a grade but no CLO levels: {1}").format(len(only), _few(only))
				)
		skip = self._not_graded_ids()
		if left := sorted(r.student for r in self.clo_levels if r.student in skip and r.outcome_levels):
			warnings.append(
				_("{0} students with W, I or V have CLO levels; they are left out: {1}").format(
					len(left), _few(left)
				)
			)
		pasted = self.pasted_clos()
		blank = {}
		for r in self._counted_level_rows():
			levels = course_results.read_levels(r.outcome_levels)
			for n in sorted(pasted):
				if n not in levels:
					blank.setdefault(n, []).append(r.student)
		for n, students in sorted(blank.items()):
			warnings.append(
				_("CLO {0} has no level for {1} students ({2}); a missed exam is 0").format(
					n, len(students), _few(students)
				)
			)
		others = [r.student for r in self.clo_levels if r.non_ie or r.other_curriculum]
		if others:
			warnings.append(
				_("{0} students are non-IE or from another curriculum and are not counted in CLOs").format(
					len(others)
				)
			)
		warnings += self._unplanned_tools()
		return warnings[:20]

	# --- stages ------------------------------------------------------------------------------------
	def _require(self, *, coordinator=False):
		# the faculty form sets flags.link_coordinator after checking the coordinator's link
		if is_manager() or (coordinator and (self.is_coordinator() or self.flags.link_coordinator)):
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

	def syllabus_problems(self) -> list[str]:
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
		return problems

	@frappe.whitelist()
	def submit_syllabus(self):
		self._require(coordinator=True)
		if problems := self.syllabus_problems():
			frappe.throw(_("Cannot submit the syllabus: {0}.").format("; ".join(problems)))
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
		"""Staff: recompute the capstone CLO counts from the passed rounds."""
		from ie_edu.capstone import scoring

		if not is_manager():
			frappe.throw(_("Only staff can compute capstone scores."), frappe.PermissionError)
		return scoring.write_clo_counts(self.name)

	@frappe.whitelist()
	def is_capstone(self) -> bool:
		from ie_edu.capstone import scoring

		return scoring.portfolio_is_capstone(self)

	@frappe.whitelist()
	def submit_results(self):
		self._require(coordinator=True)
		if problems := self.results_blocking():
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
		(results included). Each resubmission is kept as a new version."""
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


def _few(ids: list[str]) -> str:
	return ", ".join(ids[:5]) + (" ..." if len(ids) > 5 else "")
