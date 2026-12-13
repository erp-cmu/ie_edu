"""Instructors see only the portfolios (and score collections) they lecture."""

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


def score_collection_query(user: str | None = None) -> str:
	user = user or frappe.session.user
	if is_manager(user):
		return ""
	return f"`tabTABEE Score Collection`.portfolio in ({lecturer_portfolios_query(user)})"


def score_collection_has_permission(doc, ptype=None, user=None) -> bool:
	user = user or frappe.session.user
	if is_manager(user):
		return True
	return bool(
		frappe.db.exists(
			"TABEE Course Portfolio Lecturer",
			{"parent": doc.portfolio, "parenttype": "TABEE Course Portfolio", "user": user},
		)
	)
