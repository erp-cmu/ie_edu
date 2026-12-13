# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import re
from collections import Counter

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime, validate_email_address

from ie_edu.academics.registrar import admit_year, load_matchers, match_curriculum, read_rows

UPDATABLE = [
	"prename",
	"firstname_th",
	"lastname_th",
	"name_en",
	"email",
	"major",
	"level",
	"program_group",
	"plan",
	"year_admitted",
	"semester_admitted",
]


class RegistrarStudentImport(Document):
	def validate(self):
		if self.status != "Imported" and not self.file:
			frappe.throw(_("Attach the registrar file."))
		if self.has_value_changed("file") and not self.is_new():
			self.status = "Draft"

	def _plan(self):
		rows = read_rows(self.file)
		matchers = load_matchers()
		existing = {
			s.name: s for s in frappe.get_all("Student", fields=["name", "curriculum", "status", *UPDATABLE])
		}
		seen, plan, log = set(), [], []
		counts = Counter()
		no_curriculum = Counter()
		for i, row in enumerate(rows, start=1):
			sid = row.get("student_id", "")
			if not re.fullmatch(r"\d{9}", sid):
				counts["errors"] += 1
				log.append(f"Row {i}: student ID '{sid}' is not nine digits; skipped.")
				continue
			if sid in seen:
				counts["errors"] += 1
				log.append(f"Row {i}: student {sid} appears twice; second row skipped.")
				continue
			seen.add(sid)
			if not (row.get("firstname_th") or row.get("name_en")):
				counts["errors"] += 1
				log.append(f"Row {i}: student {sid} has no name; skipped.")
				continue
			curriculum, problem = match_curriculum(row, matchers)
			if problem:
				counts["without_curriculum"] += 1
				no_curriculum[(row.get("major"), row.get("level"), row.get("program_group"), problem)] += 1
			row["year_admitted"] = (
				int(row["year_admitted"]) if (row.get("year_admitted") or "").isdigit() else None
			)
			action = "update" if sid in existing else "new"
			counts["new_students" if action == "new" else "updated_students"] += 1
			plan.append((action, row, curriculum))
		not_in_file = [s for s, doc in existing.items() if s not in seen and doc.status == "Active"]
		reactivated = [s for s, doc in existing.items() if s in seen and doc.status != "Active"]
		for sid in reactivated:
			log.append(f"Student {sid} was {existing[sid].status} but is in the file; set Active again.")
		for key, n in sorted(no_curriculum.items(), key=lambda kv: -kv[1]):
			log.append(
				f"{n} students without curriculum: major {key[0]}, level {key[1]}, group {key[2]} ({key[3]})."
			)
		self.total_rows = len(rows)
		self.new_students = counts["new_students"]
		self.updated_students = counts["updated_students"]
		self.without_curriculum = counts["without_curriculum"]
		self.errors = counts["errors"]
		self.not_in_file = len(not_in_file)
		self.reactivated = len(reactivated)
		self.log = "\n".join(log) or _("No problems found.")
		return plan, not_in_file

	@frappe.whitelist()
	def preview(self):
		frappe.only_for(["EDU Manager", "System Manager"])
		self._plan()
		self.status = "Previewed"
		self.save()

	@frappe.whitelist()
	def run_import(self):
		frappe.only_for(["EDU Manager", "System Manager"])
		if self.status != "Previewed":
			frappe.throw(_("Preview the file first."))
		plan, not_in_file = self._plan()
		now = now_datetime()
		for action, row, curriculum in plan:
			values = {f: row.get(f) or None for f in UPDATABLE}
			if values["email"] and not validate_email_address(values["email"]):
				values["email"] = None
			values.update({"status": "Active", "last_imported_on": now})
			values["curriculum"] = curriculum  # the registrar data decides; no match clears it
			if action == "new":
				frappe.get_doc({"doctype": "Student", "student_id": row["student_id"], **values}).insert(
					ignore_permissions=True
				)
			else:
				doc = frappe.get_doc("Student", row["student_id"])
				doc.update(values)
				doc.save(ignore_permissions=True)
		for sid in not_in_file:
			frappe.db.set_value(
				"Student",
				sid,
				{
					"status": "Inactive",
					"status_date": now.date(),
					"status_note": f"Not in registrar import {self.name}",
				},
			)
		self.status = "Imported"
		self.imported_on = now
		delete_registrar_file(self.file)
		self.file = None
		self.save()


def delete_registrar_file(file_url: str | None) -> None:
	"""Delete every File record (and the file on disk) for the uploaded export: it holds personal data."""
	if not file_url:
		return
	for name in frappe.get_all("File", filters={"file_url": file_url}, pluck="name"):
		frappe.delete_doc("File", name, ignore_permissions=True, force=True)
