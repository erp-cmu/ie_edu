"""Export every old EDU/CAP table to CSV before the redesign.

Run: bench --site <site> execute ie_edu.migration.export_old.run --kwargs "{'out_dir': '/abs/path'}"
Writes one CSV per table (all columns, child tables included) plus files.csv,
listing File records attached to these doctypes. Output holds student data: keep it out of git.
"""

import csv
import os

import frappe


def run(out_dir: str):
	os.makedirs(out_dir, exist_ok=True)
	tables = frappe.db.sql_list(
		"""select table_name from information_schema.tables
		where table_schema = database()
		and (table_name like 'tabEDU %%' or table_name like 'tabCAP %%')
		order by table_name"""
	)
	summary = []
	doctypes = []
	for table in tables:
		rows = frappe.db.sql(f"select * from `{table}`", as_dict=True)
		name = table[3:]
		doctypes.append(name)
		path = os.path.join(out_dir, f"{name}.csv")
		cols = frappe.db.get_table_columns(name) if frappe.db.table_exists(name) else []
		with open(path, "w", newline="", encoding="utf-8") as f:
			w = csv.DictWriter(f, fieldnames=cols or (list(rows[0].keys()) if rows else []))
			w.writeheader()
			for r in rows:
				w.writerow(r)
		summary.append((name, len(rows)))

	files = frappe.get_all(
		"File",
		filters={"attached_to_doctype": ["in", doctypes]},
		fields=[
			"name",
			"file_url",
			"file_name",
			"is_private",
			"attached_to_doctype",
			"attached_to_name",
			"attached_to_field",
		],
	)
	with open(os.path.join(out_dir, "files.csv"), "w", newline="", encoding="utf-8") as f:
		w = csv.DictWriter(
			f,
			fieldnames=[
				"name",
				"file_url",
				"file_name",
				"is_private",
				"attached_to_doctype",
				"attached_to_name",
				"attached_to_field",
			],
		)
		w.writeheader()
		w.writerows(files)

	with open(os.path.join(out_dir, "summary.csv"), "w", newline="", encoding="utf-8") as f:
		w = csv.writer(f)
		w.writerow(["table", "rows"])
		w.writerows(summary)
		w.writerow(["File attachments", len(files)])
	return summary
