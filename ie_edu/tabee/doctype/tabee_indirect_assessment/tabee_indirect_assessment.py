# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from ie_edu.tabee import survey


class TABEEIndirectAssessment(Document):
	def validate(self):
		if self.source == "In-system" and not frappe.db.get_value(
			"TABEE Survey Instrument", self.instrument, "run_in_system"
		):
			frappe.throw(_("{0} does not run in the system; use source Manual.").format(self.instrument))
		duplicate = frappe.db.exists(
			self.doctype,
			{
				"instrument": self.instrument,
				"academic_year": self.academic_year,
				"docstatus": ["<", 2],
				"name": ["!=", self.name or ""],
			},
		)
		if duplicate:
			frappe.throw(_("{0} already exists for this instrument and year.").format(duplicate))
		seen = set()
		for item in self.items:
			if frappe.db.get_value("TABEE PI", item.pi, "curriculum") != self.curriculum:
				frappe.throw(
					_("Row {0}: PI {1} is not in curriculum {2}.").format(item.idx, item.pi, self.curriculum)
				)
			if item.pi in seen:
				frappe.throw(_("Row {0}: PI {1} is listed twice.").format(item.idx, item.pi))
			seen.add(item.pi)
			if self.source == "Manual":
				item.percent_pass = 0

	def before_submit(self):
		if self.source == "In-system":
			self._fill()
			if not self.respondents:
				frappe.throw(_("No one has responded yet."))
		if not self.items:
			frappe.throw(_("Add at least one PI result."))
		for item in self.items:
			if not self.scale_min <= (item.score or 0) <= self.scale_max:
				frappe.throw(
					_("Row {0}: the score must be {1} to {2}.").format(
						item.idx, self.scale_min, self.scale_max
					)
				)

	def _fill(self):
		data = survey.aggregate(self.instrument, self.academic_year)
		self.respondents, self.invited = data["respondents"], data["invited"]
		self.set("items", data["items"])

	@frappe.whitelist()
	def fill_from_responses(self) -> int:
		"""Recompute the items from the year's survey responses."""
		if self.source != "In-system":
			frappe.throw(_("Only in-system assessments are filled from responses."))
		self._fill()
		self.save()
		return self.respondents

	@frappe.whitelist()
	def add_items_from_assignment(self) -> int:
		"""Add an empty row for each PI the year's PI Assignment ticks for this measure."""
		have = {i.pi for i in self.items}
		added = 0
		for pi in survey.pis_for_measure(self.curriculum, self.academic_year, self.measure):
			if pi not in have:
				self.append(
					"items", {"pi": pi, "item": frappe.db.get_value("TABEE PI", pi, "description_th")}
				)
				added += 1
		self.save()
		return added
