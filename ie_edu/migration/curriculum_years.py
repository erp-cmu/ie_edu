"""Correct the curriculum revision years on a site that already has the reference data loaded.

  bench --site <site> execute ie_edu.migration.curriculum_years.run --kwargs "{'dry_run': True}"
  bench --site <site> execute ie_edu.migration.curriculum_years.run

REVISIONS is the department's list (Thai years, 2026-12-25). MA-IM 2564 was inferred and wrong: it is
renamed to 2565, and links (students, ...) follow. Missing revisions are copied from the latest one
before them. Safe to run again.
"""

import traceback

import frappe

REVISIONS = {
	"BA-IE": (2558, 2563, 2568),
	"BA-IEL": (2566, 2571),
	"MA-IE": (2561, 2566),
	"MA-LES": (2561, 2566),
	"MA-IM": (2565, 2569),  # four years apart is correct
	"PD-IE": (2555, 2560, 2565, 2570),
}
WRONG = {("MA-IM", 2564): 2565}


def _name(abbreviation: str, year_th: int) -> str:
	return f"{abbreviation}-{year_th - 543}"


def run(dry_run: bool = False) -> dict:
	out = {"dry_run": bool(dry_run), "renamed": [], "added": [], "unexpected": []}
	try:
		for (abbreviation, old_year), year in WRONG.items():
			old, new = _name(abbreviation, old_year), _name(abbreviation, year)
			if not frappe.db.exists("Curriculum", old):
				continue
			if frappe.db.exists("Curriculum", new):
				frappe.throw(f"Both {old} and {new} exist: merge them by hand")
			frappe.rename_doc("Curriculum", old, new, force=True, show_alert=False, rebuild_search=False)
			doc = frappe.get_doc("Curriculum", new)
			doc.revision_year_th = year  # validate sets the English year
			doc.save(ignore_permissions=True)
			out["renamed"].append(f"{old} -> {new}")

		for abbreviation, years in REVISIONS.items():
			for year in years:
				name = _name(abbreviation, year)
				if frappe.db.exists("Curriculum", name):
					continue
				source = frappe.get_all(
					"Curriculum",
					filters={"abbreviation": abbreviation, "revision_year_th": ["<", year]},
					order_by="revision_year_th desc",
					limit=1,
					pluck="name",
				)
				if not source:
					frappe.throw(f"{name} is missing and there is no earlier revision to copy")
				doc = frappe.copy_doc(frappe.get_doc("Curriculum", source[0]))
				doc.revision_year_th = year
				doc.insert(ignore_permissions=True)
				out["added"].append(doc.name)

		for c in frappe.get_all(
			"Curriculum", fields=["name", "abbreviation", "revision_year_th", "revision_year_en"]
		):
			if (
				c.revision_year_th not in REVISIONS.get(c.abbreviation, ())
				or c.revision_year_en != c.revision_year_th - 543
				or c.name != _name(c.abbreviation, c.revision_year_th)
			):
				out["unexpected"].append(c.name)
		if dry_run:
			frappe.db.rollback()
		else:
			frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		traceback.print_exc()  # bench execute hides the message of an exception
		raise
	return out
