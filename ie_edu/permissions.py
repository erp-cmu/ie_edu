import frappe


def has_app_permission() -> bool:
	"""Show the app on the apps screen only to users who can read its main doctype."""
	return bool(frappe.has_permission("EDU Curriculum", "read"))
