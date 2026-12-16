import frappe

OLD_MODULES = ("EDU IE", "Capstone Project")  # ie_edu's old module and ie_capstone_project's
ORPHAN_TABLES = ("EDU SO", "EDU Course CI CSO", "EDU Course CI CSO SO Map")  # doctypes gone, tables left
OLD_ENTRIES = ("IE Undergrad", "IE Capstone")  # desktop icons and sidebars of the old modules


def execute():
	"""Phase 7: delete the old EDU and CAP doctypes and their tables (data was exported to CSV and the
	part still needed imported into the new modules, see ie_edu.migration). Run before
	`bench uninstall-app ie_capstone_project`, so uninstalling finds no doctypes of its own to delete.

	Take the CSV export (ie_edu.migration.export_old) BEFORE deploying the code that holds this patch:
	migrate runs it and the old tables are gone afterwards."""
	for doctype in ("Desktop Icon", "Sidebar", "Workspace Sidebar", "Workspace"):
		if not frappe.db.exists("DocType", doctype):
			continue
		for name in OLD_ENTRIES:
			if frappe.db.exists(doctype, name):
				frappe.delete_doc(doctype, name, ignore_permissions=True, force=True)

	for module in OLD_MODULES:
		# parents first, then their child tables
		for doctype in frappe.get_all("DocType", {"module": module}, pluck="name", order_by="istable asc"):
			frappe.delete_doc("DocType", doctype, ignore_permissions=True, force=True)
			frappe.db.sql_ddl(f"drop table if exists `tab{doctype}`")
		if frappe.db.exists("Module Def", module):
			frappe.delete_doc("Module Def", module, ignore_permissions=True, force=True)

	for name in ORPHAN_TABLES:
		frappe.db.sql_ddl(f"drop table if exists `tab{name}`")
