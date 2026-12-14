"""Paste-and-preview import of capstone groups, one row per student:
Student ID | Section | Project title | Advisor ie_code | Co-advisor ie_code (tab-separated, as pasted from
Excel). Rows with the same project title form one group. A group whose sections match an existing group
of the same run updates it; otherwise a new group is created."""

import frappe
from frappe import _
from frappe.utils import today

from ie_edu.capstone.doctype.capstone_group.capstone_group import open_round
from ie_edu.capstone.utils import ensure_section, sections_label, year_setting
from ie_edu.tabee.utils import is_manager

COLUMNS = ("student", "section", "project_title", "advisor", "co_advisor")


def _parse(text: str) -> list[dict]:
	rows = []
	for n, line in enumerate((text or "").splitlines(), 1):
		if not line.strip():
			continue
		cells = [c.strip() for c in line.split("\t")]
		if n == 1 and not cells[0].isdigit():
			continue  # header row
		cells += [""] * (len(COLUMNS) - len(cells))
		rows.append({"line": n, **dict(zip(COLUMNS, cells[: len(COLUMNS)], strict=True))})
	return rows


@frappe.whitelist()
def preview(text: str, curriculum: str, academic_year: str, semester: str) -> dict:
	if not is_manager():
		frappe.throw(_("Only staff can import groups."), frappe.PermissionError)
	rows = _parse(text)
	errors, warnings = [], []
	groups: dict[str, dict] = {}
	students = {
		s.name: s
		for s in frappe.get_all(
			"Student",
			{"name": ["in", [r["student"] for r in rows] or [""]]},
			["name", "full_name_th", "curriculum", "status"],
		)
	}
	faculty = set(frappe.get_all("IE Faculty", pluck="name"))
	setting = year_setting(academic_year)
	seen_students = {}

	for r in rows:
		line = _("Line {0}").format(r["line"])
		s = students.get(r["student"])
		if not s:
			errors.append(_("{0}: student {1} is not in the registrar list.").format(line, r["student"]))
		elif s.curriculum != curriculum:
			errors.append(
				_("{0}: student {1} is in {2}, not {3}.").format(line, r["student"], s.curriculum, curriculum)
			)
		elif s.status != "Active":
			warnings.append(_("{0}: student {1} is {2}.").format(line, r["student"], s.status))
		if r["student"] in seen_students:
			errors.append(
				_("{0}: student {1} is also on line {2}.").format(
					line, r["student"], seen_students[r["student"]]
				)
			)
		seen_students[r["student"]] = r["line"]
		if not r["section"]:
			errors.append(_("{0}: no section.").format(line))
		if not r["project_title"]:
			errors.append(_("{0}: no project title.").format(line))
		for field in ("advisor", "co_advisor"):
			if r[field] and r[field] not in faculty:
				errors.append(_("{0}: {1} is not an IE Faculty code.").format(line, r[field]))
		g = groups.setdefault(
			r["project_title"],
			{
				"project_title": r["project_title"],
				"advisor": r["advisor"],
				"co_advisor": r["co_advisor"],
				"sections": [],
				"members": [],
			},
		)
		if r["advisor"] != g["advisor"] or r["co_advisor"] != g["co_advisor"]:
			errors.append(_("{0}: advisors differ from the group's first row.").format(line))
		if r["section"] and r["section"] not in g["sections"]:
			g["sections"].append(r["section"])
		g["members"].append(
			{"student": r["student"], "student_name": s.full_name_th if s else "", "section": r["section"]}
		)

	section_owner = {}
	for g in groups.values():
		g["sections_label"] = sections_label(g["sections"])
		for sec in g["sections"]:
			if sec in section_owner:
				errors.append(
					_("Section {0} is in two groups: {1} and {2}.").format(
						sec, section_owner[sec], g["project_title"]
					)
				)
			section_owner[sec] = g["project_title"]
		if not setting.group_min <= len(g["members"]) <= setting.group_max:
			errors.append(
				_("{0}: {1} students; a group has {2} to {3}.").format(
					g["sections_label"], len(g["members"]), setting.group_min, setting.group_max
				)
			)
		g["existing"] = _existing(g["sections"], curriculum, academic_year, semester)
		if g["existing"]:
			current = frappe.get_doc("Capstone Group", g["existing"])
			now = (
				sorted((m.student, m.section or "") for m in current.members if m.status != "Removed"),
				sorted(s.section for s in current.sections),
			)
			new = (sorted((m["student"], m["section"]) for m in g["members"]), sorted(g["sections"]))
			busy = open_round(g["existing"])
			if now != new and busy:
				errors.append(
					_(
						"{0}: members or sections change but round {1} is open; cancel or finish it first."
					).format(g["sections_label"], busy)
				)

	warnings += _load_warnings(groups.values(), academic_year, setting.advisor_soft_limit)
	return {
		"groups": sorted(groups.values(), key=lambda g: g["sections_label"]),
		"errors": errors,
		"warnings": warnings,
	}


def _existing(sections, curriculum, academic_year, semester):
	match = frappe.db.sql(
		"""select g.name from `tabCapstone Group` g
		join `tabCapstone Group Section` s on s.parent = g.name and s.parenttype = 'Capstone Group'
		where g.curriculum = %s and g.academic_year = %s and g.semester = %s and s.section in %s
		limit 1""",
		(curriculum, academic_year, semester, tuple(sections) or ("",)),
	)
	return match[0][0] if match else None


def _load_warnings(groups, academic_year, limit) -> list[str]:
	"""Advisors over the year's soft limit after the import (all curricula and semesters)."""
	replaced = {g["existing"] for g in groups if g["existing"]}
	counts: dict[str, int] = {}
	for name, advisor in frappe.get_all(
		"Capstone Group",
		{"academic_year": academic_year, "status": ["!=", "Withdrawn"]},
		["name", "advisor"],
		as_list=True,
	):
		if name not in replaced and advisor:
			counts[advisor] = counts.get(advisor, 0) + 1
	for g in groups:
		if g["advisor"]:
			counts[g["advisor"]] = counts.get(g["advisor"], 0) + 1
	return [
		_("Advisor {0} would have {1} groups (soft limit {2}).").format(a, n, limit)
		for a, n in sorted(counts.items())
		if n > limit
	]


@frappe.whitelist()
def apply(text: str, curriculum: str, academic_year: str, semester: str) -> dict:
	result = preview(text, curriculum, academic_year, semester)
	if result["errors"]:
		frappe.throw(_("Fix the errors in the preview first."))
	created = updated = 0
	for g in result["groups"]:
		doc = (
			frappe.get_doc("Capstone Group", g["existing"])
			if g["existing"]
			else frappe.new_doc("Capstone Group")
		)
		doc.update(
			{
				"curriculum": curriculum,
				"academic_year": academic_year,
				"semester": semester,
				"project_title": g["project_title"],
				"advisor": g["advisor"] or None,
				"co_advisor": g["co_advisor"] or None,
				"source": "Import",
			}
		)
		doc.set("sections", [{"section": ensure_section(s)} for s in g["sections"]])
		# members missing from the import leave the group (kept as Removed); new ones are marked added
		# when the group was already confirmed
		confirmed = bool(g["existing"]) and doc.status != "Forming"
		added = {"added_on": today(), "add_reason": _("Added by import")} if confirmed else {}
		listed = {m["student"]: m["section"] for m in g["members"]}
		for row in doc.members:
			if row.student in listed:
				if row.status == "Removed":
					row.update({"status": "Active", "reason": None, "removed_on": None, **added})
				row.section = listed.pop(row.student)
			elif row.status != "Removed":
				row.status, row.reason, row.removed_on = "Removed", _("Not in the latest import"), today()
		for student, section in listed.items():
			doc.append("members", {"student": student, "section": section, "status": "Active", **added})
		doc.flags.member_change = True
		doc.save()
		if g["existing"]:
			updated += 1
		else:
			created += 1
	return {"created": created, "updated": updated}
