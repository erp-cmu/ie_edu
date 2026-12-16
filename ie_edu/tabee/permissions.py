"""Instructors see only the portfolios they lecture."""

import frappe

from ie_edu.tabee.utils import is_manager, lecturer_portfolios_query


def portfolio_query(user: str | None = None) -> str:
	user = user or frappe.session.user
	if is_manager(user):
		return ""
	return f"`tabTABEE Course Portfolio`.name in ({lecturer_portfolios_query(user)})"


def portfolio_has_permission(doc, ptype=None, user=None) -> bool:
	user = user or frappe.session.user
	if is_manager(user):
		return True
	return any(row.user == user for row in doc.get("lecturers") or [])
