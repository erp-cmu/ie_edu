"""Shared helpers for the Capstone module."""

import frappe
from frappe import _


def year_setting(academic_year: str) -> frappe._dict:
	"""The year's Capstone Year Setting, or the defaults when there is none."""
	values = frappe.db.get_value(
		"Capstone Year Setting",
		academic_year,
		["advisor_soft_limit", "group_min", "group_max"],
		as_dict=True,
	)
	return values or frappe._dict(advisor_soft_limit=3, group_min=2, group_max=6)


def ensure_section(section: str) -> str:
	"""Sections are shared records named by their number; create one the first time it is used."""
	section = str(section).strip()
	if not section:
		frappe.throw(_("Section is empty."))
	if not frappe.db.exists("Section", section):
		frappe.get_doc({"doctype": "Section", "section_number": section}).insert(ignore_permissions=True)
	return section


def sections_label(sections: list[str]) -> str:
	"""`701`, `706-707` for a consecutive run, otherwise `701, 705`."""
	items = sorted(sections, key=lambda s: (len(s), s))
	if len(items) > 1 and all(s.isdigit() for s in items):
		numbers = [int(s) for s in items]
		if numbers == list(range(numbers[0], numbers[0] + len(numbers))):
			return f"{items[0]}-{items[-1]}"
	return ", ".join(items)
