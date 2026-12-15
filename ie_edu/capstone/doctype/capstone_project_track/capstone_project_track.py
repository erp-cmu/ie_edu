# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.capstone.rounds import fill_committee_names

ROUNDS = ("Proposal", "Progressive", "Final")
from ie_edu.capstone.people import type_for


class CapstoneProjectTrack(Document):
	def _validate_links(self):
		# the role decides each committee member's DocType; set it before Frappe checks the links
		for row in self.committee:
			row.member_type = type_for(row.role)
		super()._validate_links()

	def validate(self):
		fill_committee_names(self)
		seen = set()
		for row in self.projects:
			if row.group in seen:
				frappe.throw(_("Group {0} is listed twice.").format(row.group))
			seen.add(row.group)
			g = frappe.db.get_value(
				"Capstone Group",
				row.group,
				["curriculum", "academic_year", "semester", "status"],
				as_dict=True,
			)
			if (g.curriculum, g.academic_year, str(g.semester)) != (
				self.curriculum,
				self.academic_year,
				str(self.semester),
			):
				frappe.throw(
					_("Group {0} belongs to {1} {2}/{3}; a track holds projects of one run only.").format(
						row.group, g.curriculum, g.academic_year, g.semester
					)
				)
			if g.status == "Withdrawn":
				frappe.throw(_("Group {0} has withdrawn.").format(row.group))
			other = frappe.db.sql(
				"""select t.name from `tabCapstone Project Track` t
				join `tabCapstone Track Project` p on p.parent = t.name and p.parenttype = 'Capstone Project Track'
				where p.`group` = %s and t.name != %s limit 1""",
				(row.group, self.name or ""),
			)
			if other:
				frappe.throw(_("Group {0} is already in track {1}.").format(row.group, other[0][0]))

	def advisor_pool(self) -> list[str]:
		"""Distinct advisors and co-advisors of the track's projects."""
		pool = []
		for row in self.projects:
			for code in frappe.db.get_value("Capstone Group", row.group, ["advisor", "co_advisor"]):
				if code and code not in pool:
					pool.append(code)
		return pool

	def committee_for(self, group: str, round_type: str) -> list[dict]:
		"""The committee of one project in one round: listed members for that round, plus the other
		projects' advisors when the track says so, minus the project's own advisors."""
		own = set(frappe.db.get_value("Capstone Group", group, ["advisor", "co_advisor"])) - {None}
		rows, seen = [], set()
		for c in self.committee:
			if c.rounds not in ("All Rounds", round_type):
				continue
			if c.member in own or c.member in seen:
				continue
			seen.add(c.member)
			rows.append({"role": c.role, "rounds": c.rounds, "member": c.member})
		if self.advisors_as_committee:
			for code in self.advisor_pool():
				if code in own or code in seen:
					continue
				seen.add(code)
				rows.append({"role": "Departmental Committee", "rounds": "All Rounds", "member": code})
		return rows

	@frappe.whitelist()
	def create_rounds(self, round_type: str) -> int:
		"""A round of this type for each project that has none yet (re-rounds come from the failed round)."""
		if round_type not in ROUNDS:
			frappe.throw(_("Unknown round {0}.").format(round_type))
		created = 0
		for row in self.projects:
			if frappe.db.exists(
				"Capstone Round",
				{"group": row.group, "round_type": round_type, "status": ["!=", "Cancelled"]},
			):
				continue  # restarts of cancelled rounds are created here too
			frappe.get_doc(
				{
					"doctype": "Capstone Round",
					"group": row.group,
					"round_type": round_type,
					"track": self.name,
				}
			).insert()
			created += 1
		return created
