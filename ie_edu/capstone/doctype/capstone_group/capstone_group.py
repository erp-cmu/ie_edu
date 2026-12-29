# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, today

from ie_edu.capstone.people import person_name
from ie_edu.capstone.utils import ensure_section, sections_label, year_setting


class CapstoneGroup(Document):
	def validate(self):
		# not fetch_from: that needs read permission on IE Faculty, which EDU Manager does not have
		self.advisor_name = person_name("IE Faculty", self.advisor)
		self.co_advisor_name = person_name("IE Faculty", self.co_advisor)
		sections = []
		for row in self.sections:
			row.section = ensure_section(row.section)
			if row.section in sections:
				frappe.throw(_("Section {0} is listed twice.").format(row.section))
			sections.append(row.section)
		self.sections_label = sections_label(sections)
		self.title = f"{self.sections_label} {(self.project_title or '').strip()}"[:140].strip()

		students = set()
		active = [m for m in self.members if m.status != "Removed"]
		for m in self.members:
			if m.student in students:
				frappe.throw(_("Student {0} is listed twice.").format(m.student))
			if m.status != "Removed":
				students.add(m.student)
			if not m.section and len(sections) == 1:
				m.section = sections[0]
			if m.section and m.section not in sections:
				frappe.throw(
					_("Row {0}: section {1} is not one of the group's sections ({2}).").format(
						m.idx, m.section, self.sections_label
					)
				)
			curriculum = frappe.db.get_value("Student", m.student, "curriculum")
			if curriculum != self.curriculum:
				frappe.msgprint(
					_("Student {0} is in curriculum {1}, not {2}.").format(
						m.student, curriculum, self.curriculum
					),
					indicator="orange",
					alert=True,
				)

		if self.status != "Withdrawn" and active:
			setting = year_setting(self.academic_year)
			if len(active) > setting.group_max:
				frappe.throw(
					_("A group has at most {0} students; this one has {1}.").format(
						setting.group_max, len(active)
					)
				)
			if len(active) < setting.group_min:
				frappe.msgprint(
					_("The group has {0} active students, fewer than {1}.").format(
						len(active), setting.group_min
					),
					indicator="orange",
					alert=True,
				)
		self._check_overlaps(sections, students)
		self._check_member_changes()
		self._check_open_round()

	def _check_overlaps(self, sections, students):
		"""No student in two groups, and no section in two groups, in one run of a curriculum."""
		others = frappe.get_all(
			"Capstone Group",
			{
				"curriculum": self.curriculum,
				"academic_year": self.academic_year,
				"semester": self.semester,
				"status": ["!=", "Withdrawn"],
				"name": ["!=", self.name or ""],
			},
			pluck="name",
		)
		if not others or self.status == "Withdrawn":
			return
		for section, group in frappe.get_all(
			"Capstone Group Section",
			{"parent": ["in", others], "parenttype": "Capstone Group", "section": ["in", sections or [""]]},
			["section", "parent"],
			as_list=True,
		):
			frappe.throw(_("Section {0} already belongs to group {1}.").format(section, group))
		for student, group in frappe.get_all(
			"Capstone Group Member",
			{
				"parent": ["in", others],
				"parenttype": "Capstone Group",
				"student": ["in", list(students) or [""]],
				"status": ["!=", "Removed"],
			},
			["student", "parent"],
			as_list=True,
		):
			frappe.throw(_("Student {0} is already in group {1}.").format(student, group))

	def _check_member_changes(self):
		"""Once the advisor has confirmed, members join or leave only through Add Member and Remove
		Member (or the import), so every change is marked on its row."""
		if self.is_new() or self.flags.member_change:
			return
		before = self.get_doc_before_save()
		if not before or before.status == "Forming":
			return

		def people(doc):
			return sorted((m.student, m.status or "Active") for m in doc.members)

		if people(before) != people(self):
			frappe.throw(
				_("The group is {0}: use Add Member or Remove Member so the change is recorded.").format(
					_(before.status)
				),
				title=_("Member change"),
			)

	def _check_open_round(self):
		"""Members and sections are fixed while a round is open: cancel or finish it first."""
		if self.is_new():
			return
		before = self.get_doc_before_save()
		if not before:
			return

		def snapshot(doc):
			return (
				sorted((m.student, m.section or "", m.status or "Active") for m in doc.members),
				sorted(s.section for s in doc.sections),
			)

		if snapshot(before) == snapshot(self):
			return
		block_if_open_round(self.name)

	@frappe.whitelist()
	def remove_member(self, student: str, reason: str, removed_on: str | None = None):
		"""The member leaves the group (kept as Removed); later rounds leave them out."""
		self.check_permission("write")
		row = next((m for m in self.members if m.student == student and m.status != "Removed"), None)
		if not row:
			frappe.throw(_("{0} is not an active member of this group.").format(student))
		row.status, row.reason, row.removed_on = "Removed", reason, getdate(removed_on or today())
		self.flags.member_change = True
		self.save()

	@frappe.whitelist()
	def add_member(self, student: str, reason: str, section: str | None = None, added_on: str | None = None):
		"""A student joins the group; the row is marked with the date and reason. A student removed
		earlier is made active again on their row."""
		self.check_permission("write")
		values = {
			"status": "Active",
			"section": section,
			"added_on": getdate(added_on or today()),
			"add_reason": reason,
			"removed_on": None,
			"reason": None,
		}
		row = next((m for m in self.members if m.student == student), None)
		if row and row.status != "Removed":
			frappe.throw(_("{0} is already a member.").format(student))
		if row:
			row.update(values)
		else:
			self.append("members", {"student": student, **values})
		self.flags.member_change = True
		self.save()


def open_round(group: str) -> str | None:
	return frappe.db.get_value("Capstone Round", {"group": group, "status": "Open"}, "name")


def block_if_open_round(group: str) -> None:
	name = open_round(group)
	if name:
		frappe.throw(
			_(
				"Group {0} has an open round ({1}). Cancel or finish the round before changing members or sections."
			).format(group, name),
			title=_("Round in progress"),
		)
