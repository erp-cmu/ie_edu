import frappe

EDU_MANAGER = "EDU Manager"  # curriculum admins: full access to the EDU IE doctypes


def ensure_roles():
	"""Create the roles the EDU IE doctypes refer to.

	Run before the doctypes are synced (a pre_model_sync patch) and on install, because a doctype's
	permission rows need their roles to exist.
	"""
	if not frappe.db.exists("Role", EDU_MANAGER):
		frappe.get_doc({"doctype": "Role", "role_name": EDU_MANAGER, "desk_access": 1}).insert(
			ignore_permissions=True
		)


def after_install():
	ensure_roles()
