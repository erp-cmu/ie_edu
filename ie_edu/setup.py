import frappe

EDU_MANAGER = "EDU Manager"  # staff: full access to ie_edu doctypes
INSTRUCTOR = "Instructor"  # faculty: their own course portfolios only

ROLES = [EDU_MANAGER, INSTRUCTOR]


def ensure_roles():
	"""Create the roles the ie_edu doctypes refer to.

	Run before the doctypes are synced (a pre_model_sync patch) and on install, because a doctype's
	permission rows need their roles to exist.
	"""
	for role in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(
				ignore_permissions=True
			)


def after_install():
	ensure_roles()
