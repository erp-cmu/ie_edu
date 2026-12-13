"""Create Course records from the old EDU Course export (phase 0 CSV). Existing courses are kept."""

import csv

import frappe


def run(csv_path):
	added = 0
	with open(csv_path, encoding="utf-8") as f:
		for r in csv.DictReader(f):
			number = str(r["course_number"]).strip()
			if frappe.db.exists("Course", number):
				continue
			frappe.get_doc(
				{
					"doctype": "Course",
					"course_number": number,
					"abbreviation": r["abbreviation"],
					"course_name_en": r["course_name_en"].strip(),
					"course_name_th": r["course_name_th"].strip(),
				}
			).insert()
			added += 1
	frappe.db.commit()
	return added
