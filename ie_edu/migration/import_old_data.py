"""Phase 7: bring the old EDU/CAP data that is still needed into the new modules, from the phase 0 CSV
export (`ie_edu.migration.export_old`).

Run: bench --site <site> execute ie_edu.migration.import_old_data.run --kwargs
  "{'export_dir': '/abs/path/export_<date>'}"

What it does (decided 2026-12-16, see docs/redesign-plan.md, Migration steps):

1. Assessment tools: the old five (Assignment, Final Exam, Homework, Midterm Exam, Quiz). Test tools
   "Midterm" and "Exam", where present, are merged into "Midterm Exam" and "Final Exam".
2. Capstone, the 2569/1 Proposal round of IEL-2023: each CAP Group becomes a Capstone Group (sections
   from the group number, advisor and members). One project track holds them, with every lecturer who
   scored groups as its departmental committee; the track's Create Rounds makes each group's Proposal
   round (evaluations, complexity reviews) and the old CLO scores are filled in. Staff send the
   evaluators' links from that track. An evaluation is Submitted when every old record behind it was submitted (the new
   IE-Project fields, which the old system did not have, stay blank); otherwise it stays Pending.
   - Scores of an advisor's group come from that group's advisor; CLO scores given to a group's
     students by another lecturer fill the advisor's missing CLOs (KP gave group 701's CLO 4).
   - In an evaluation that was never submitted, 0 is taken as "not filled in" and left blank.

Everything runs in one transaction: any error rolls it all back. It refuses to run twice (imported
groups of the run already exist).
"""

import collections
import csv
import os

import frappe
from frappe.utils import get_datetime

from ie_edu.capstone.utils import ensure_section

OLD_TOOLS = ("Assignment", "Final Exam", "Homework", "Midterm Exam", "Quiz")
TEST_TOOLS = {"Midterm": "Midterm Exam", "Exam": "Final Exam"}

CURRICULUM = {"IEL-2023": "BA-IEL-2023"}
YEAR = {"2026": "2569", "2025": "2568"}
SEMESTER = "1"  # the old round was held in 2569/1
ROUND_TYPE = "Proposal"
COMMITTEE = "Departmental Committee"


def _rows(export_dir, name):
	with open(os.path.join(export_dir, f"{name}.csv"), encoding="utf-8") as f:
		return list(csv.DictReader(f))


def _faculty(employee: str) -> str:
	code = frappe.db.get_value("IE Faculty", {"employee": employee}, "name")
	if not code:
		frappe.throw(f"No IE Faculty for employee {employee}")
	return code


def run(export_dir: str) -> dict:
	try:
		out = {"tools": _tools(), **_capstone(export_dir)}
		frappe.db.commit()
		return out
	except Exception:
		frappe.db.rollback()
		raise


# 1. assessment tools ----------------------------------------------------------------------------------


def _tools() -> list[str]:
	added = []
	for tool in OLD_TOOLS:
		if not frappe.db.exists("Assessment Tool", tool):
			frappe.get_doc({"doctype": "Assessment Tool", "assessment_tool": tool}).insert()
			added.append(tool)
	for test, real in TEST_TOOLS.items():
		if frappe.db.exists("Assessment Tool", test):
			frappe.rename_doc("Assessment Tool", test, real, merge=True, force=True)
			added.append(f"{test} -> {real}")
	return added


# 2. capstone ------------------------------------------------------------------------------------------


def _capstone(export_dir: str) -> dict:
	groups = _rows(export_dir, "CAP Group")
	members = collections.defaultdict(list)
	for m in sorted(_rows(export_dir, "CAP Group Table"), key=lambda r: int(r["idx"])):
		members[m["parent"]].append(m["student_id"])
	evals = {e["name"]: e for e in _rows(export_dir, "CAP Eval")}
	scores = collections.defaultdict(list)
	for s in _rows(export_dir, "CAP Eval Score"):
		scores[s["parent"]].append(s)

	advisor_of = {g["name"]: _faculty(g["advisor"]) for g in groups}
	group_of_student = {sid: g for g, ids in members.items() for sid in ids}

	# old scores by (new evaluator role, faculty, old group) -> {(student or None, clo): value}, and
	# whether every old record behind it was submitted
	values = collections.defaultdict(dict)
	submitted = collections.defaultdict(lambda: True)
	last_change = {}
	committee = []
	for e in evals.values():
		if e["evaluation_round"] != ROUND_TYPE:
			continue
		person = _faculty(e["evaluator"])
		clo = int(e["clo_number"])
		done = e["docstatus"] == "1"
		for s in scores[e["name"]]:
			raw = s["score_scaled"] or s["score_raw"]
			if s["recipient_type"] == "CAP Group":
				key, cell = (COMMITTEE, person, s["recipient_type_dynamic"]), (None, clo)
				if person not in committee:
					committee.append(person)
			else:
				group = group_of_student[s["recipient_type_dynamic"]]
				# a group's students are scored in its advisor's evaluation, whoever entered them
				key, cell = ("Advisor", advisor_of[group], group), (s["recipient_type_dynamic"], clo)
			submitted[key] = submitted[key] and done
			if raw in (None, "") or (not done and float(raw) == 0):
				continue  # an unsubmitted 0 is an untouched default
			values[key][cell] = raw
			last_change[key] = max(last_change.get(key, e["modified"]), e["modified"])
	report = {"groups": [], "rounds": [], "evaluations": collections.Counter(), "values": 0}
	groups = sorted(groups, key=lambda r: r["group_number"])
	new_group = {}  # new group name -> old CAP Group name
	for g in groups:
		year = YEAR[g["evaluation_year"]]
		curriculum = CURRICULUM[g["curriculum"]]
		if frappe.get_all(
			"Capstone Group",
			filters=[
				["academic_year", "=", year],
				["semester", "=", SEMESTER],
				["curriculum", "=", curriculum],
				["Capstone Group Section", "section", "=", g["group_number"]],
			],
		):
			frappe.throw(f"Section {g['group_number']} of {year}/{SEMESTER} already has a group.")
		section = ensure_section(g["group_number"])  # members link to it before the group is validated
		group = frappe.get_doc(
			{
				"doctype": "Capstone Group",
				"curriculum": curriculum,
				"academic_year": year,
				"semester": SEMESTER,
				"course": g.get("capstone_course") or "255491",
				"status": "Advisor Confirmed",
				"source": "Import",
				"project_title": (g.get("project_title_th") or g.get("project_title_en") or "").strip()
				or None,
				"advisor": advisor_of[g["name"]],
				"co_advisor": _faculty(g["coadvisor"]) if g.get("coadvisor") else None,
				"sections": [{"section": section}],
				"members": [{"student": sid, "section": section} for sid in members[g["name"]]],
			}
		).insert()
		group.add_comment("Info", f"Imported from the old system: CAP Group {g['name']}")
		report["groups"].append(f"{group.name} ({g['group_number']})")
		new_group[group.name] = g["name"]

	# one project track for the old round, as staff would set it up: the groups and the committee; its
	# Create Rounds makes each group's round (with evaluations and complexity reviews), and staff send
	# the evaluators' links from it
	first = groups[0]
	track = frappe.get_doc(
		{
			"doctype": "Capstone Project Track",
			"track_name": f"{ROUND_TYPE} (imported from the old system)",
			"curriculum": CURRICULUM[first["curriculum"]],
			"academic_year": YEAR[first["evaluation_year"]],
			"semester": SEMESTER,
			"projects": [{"group": name} for name in new_group],
			"committee": [{"role": COMMITTEE, "rounds": ROUND_TYPE, "member": c} for c in committee],
		}
	).insert()
	track.create_rounds(ROUND_TYPE)
	report["track"] = track.name

	for rnd in frappe.get_all("Capstone Round", {"track": track.name}, ["name", "group"]):
		report["rounds"].append(rnd.name)
		old_group = new_group[rnd.group]
		for ev in frappe.get_all(
			"Capstone Evaluation", {"round": rnd.name}, ["name", "evaluator_role", "evaluator"]
		):
			key = (ev.evaluator_role, ev.evaluator, old_group)
			doc = frappe.get_doc("Capstone Evaluation", ev.name)
			cells = values.get(key, {})
			if cells:
				doc.set_values(
					[
						{"student": student, "field": f"CLO {clo}", "value": value}
						for (student, clo), value in sorted(cells.items(), key=lambda kv: (kv[0][0] or "", kv[0][1]))
					]
				)
				report["values"] += len(cells)
			if cells and submitted[key]:
				doc.status = "Submitted"
				doc.submitted_on = get_datetime(last_change[key])
			doc.save(ignore_permissions=True)
			doc.add_comment(
				"Info",
				"Imported from the old system"
				+ (": submitted there" if doc.status == "Submitted" else ": not submitted there")
				+ ("" if cells else " (no scores)"),
			)
			report["evaluations"][f"{ev.evaluator_role} {doc.status}"] += 1
	report["evaluations"] = dict(report["evaluations"])
	return report



def verify(export_dir: str) -> dict:
	"""Compare every old Proposal score with the imported evaluation cells. Run after `run`:
	bench --site <site> execute ie_edu.migration.import_old_data.verify --kwargs "{'export_dir': '...'}"
	"""
	members = {m["student_id"]: m["parent"] for m in _rows(export_dir, "CAP Group Table")}
	groups = {g["name"]: g for g in _rows(export_dir, "CAP Group")}
	new_group = {}
	for old, g in groups.items():
		found = frappe.get_all(
			"Capstone Group",
			filters=[
				["academic_year", "=", YEAR[g["evaluation_year"]]],
				["semester", "=", SEMESTER],
				["Capstone Group Section", "section", "=", g["group_number"]],
			],
			fields=["name", "advisor"],
		)
		if not found:
			frappe.throw(f"Group {g['group_number']} was not imported.")
		new_group[old] = found[0]
	cells = {}
	for old, ng in new_group.items():
		for e in frappe.get_all(
			"Capstone Evaluation", {"group": ng.name}, ["name", "evaluator", "evaluator_role"]
		):
			for x in frappe.get_all(
				"Capstone Evaluation Entry", {"parent": e.name}, ["student", "clo_number", "value"]
			):
				if x.clo_number:
					cells[(e.evaluator, old, x.student or None, x.clo_number)] = x.value
	evals = {e["name"]: e for e in _rows(export_dir, "CAP Eval")}
	result = {"match": 0, "unsubmitted_zero_blank": 0, "mismatch": []}
	for s in _rows(export_dir, "CAP Eval Score"):
		e = evals[s["parent"]]
		if e["evaluation_round"] != ROUND_TYPE:
			continue
		clo, want = int(e["clo_number"]), s["score_scaled"] or s["score_raw"]
		if s["recipient_type"] == "CAP Group":
			key = (_faculty(e["evaluator"]), s["recipient_type_dynamic"], None, clo)
		else:
			old = members[s["recipient_type_dynamic"]]
			key = (new_group[old].advisor, old, s["recipient_type_dynamic"], clo)
		got = cells.get(key)
		if got in (None, "") and e["docstatus"] == "0" and float(want or 0) == 0:
			result["unsubmitted_zero_blank"] += 1
		elif got not in (None, "") and float(got) == float(want):
			result["match"] += 1
		else:
			result["mismatch"].append({"cell": key, "old": want, "new": got})
	return result
