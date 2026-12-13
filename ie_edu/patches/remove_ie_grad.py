import frappe


def execute():
	"""Remove the IE Grad desktop icon and sidebar: Master/PhD modules come later, named by framework."""
	for doctype in ("Desktop Icon", "Sidebar", "Workspace Sidebar"):
		if frappe.db.exists("DocType", doctype) and frappe.db.exists(doctype, "IE Grad"):
			frappe.delete_doc(doctype, "IE Grad", ignore_permissions=True, force=True)
