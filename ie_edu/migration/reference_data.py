"""Reference data: the setup a new site needs before staff use it, copied from ic2-dev.

On ic2-dev:
  bench --site ic2 execute ie_edu.migration.reference_data.export --kwargs "{'out_dir': '/abs/ref_<date>'}"
On ic2-stage or ic2-prod (after migrate):
  bench --site <site> execute ie_edu.migration.reference_data.load --kwargs "{'in_dir': '/abs/ref_<date>'}"

export writes one JSON file per doctype plus manifest.json. The folder holds student data: copy it to
the server by hand and keep it out of git.

load inserts the records in dependency order, keeping their names, and skips a record that already
exists. Run it with dry_run=True first: it reports the same and saves nothing. A skipped record whose fields differ from the file is listed under "differs" (it is not
changed). Everything runs in one transaction: any error rolls it all back.

Test records are not part of it: portfolios, access links, sections, capstone groups, tracks, rounds,
evaluations and complexity reviews. Assessment tools come from `import_old_data`. See
docs/redesign-plan.md, "Staging (ic2-stage)".
"""

import json
import os
import traceback

import frappe
from frappe.model import default_fields
from frappe.utils import now

# Dependency order: links point only to doctypes earlier in the list.
DOCTYPES = (
	"Curriculum",
	"Academic Year",
	"Course",
	"Student",
	"TABEE PO",
	"TABEE TK",
	"TABEE PI",
	"TABEE PI Assignment",
	"TABEE Assessment Policy",
	"TABEE Complexity Criterion",
	"TABEE Survey Instrument",
	"Capstone Plan",
	"Capstone Year Setting",
)

# Kept apart from the record body: names are stored, the rest is set again by the target site.
SKIP = set(default_fields) | {"amended_from", "_user_tags", "_comments", "_assign", "_liked_by", "_seen"}
CHILD_SKIP = SKIP | {"parent", "parentfield", "parenttype"}


def _file(dir_: str, doctype: str) -> str:
	return os.path.join(dir_, frappe.scrub(doctype) + ".json")


def _body(doc) -> dict:
	"""The record's own values, child rows included, without names and timestamps."""
	out = {}
	for df in doc.meta.fields:
		if df.fieldtype in frappe.model.table_fields:
			out[df.fieldname] = [
				{k: v for k, v in row.as_dict(convert_dates_to_str=True).items() if k not in CHILD_SKIP}
				for row in doc.get(df.fieldname)
			]
		elif df.fieldtype not in frappe.model.no_value_fields and df.fieldname not in SKIP:
			out[df.fieldname] = doc.get(df.fieldname)
	return json.loads(frappe.as_json(out))  # dates and decimals as JSON gives them


def export(out_dir: str) -> dict:
	os.makedirs(out_dir, exist_ok=True)
	counts = {}
	for doctype in DOCTYPES:
		names = frappe.get_all(doctype, order_by="name asc", pluck="name")
		records = [{"name": n, **_body(frappe.get_doc(doctype, n))} for n in names]
		with open(_file(out_dir, doctype), "w", encoding="utf-8") as f:
			json.dump(records, f, ensure_ascii=False, indent=1)
		counts[doctype] = len(records)
	manifest = {"site": frappe.local.site, "exported_on": now(), "counts": counts}
	with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
		json.dump(manifest, f, ensure_ascii=False, indent=1)
	return manifest


def _same(doctype: str, name: str, record: dict) -> bool:
	return _body(frappe.get_doc(doctype, name)) == {k: v for k, v in record.items() if k != "name"}


def load(in_dir: str, dry_run: bool = False) -> dict:
	"""dry_run: insert everything, report, then roll back (nothing is saved)."""
	with open(os.path.join(in_dir, "manifest.json"), encoding="utf-8") as f:
		manifest = json.load(f)
	out = {"from": f"{manifest['site']} {manifest['exported_on']}", "dry_run": bool(dry_run)}
	try:
		for doctype in DOCTYPES:
			with open(_file(in_dir, doctype), encoding="utf-8") as f:
				records = json.load(f)
			inserted, skipped, differs = 0, 0, []
			for record in records:
				name = record["name"]
				if frappe.db.exists(doctype, name):
					skipped += 1
					if not _same(doctype, name, record):
						differs.append(name)
					continue
				doc = frappe.get_doc({"doctype": doctype, **{k: v for k, v in record.items() if k != "name"}})
				doc.insert(ignore_permissions=True, set_name=name)
				if doc.name != name:
					frappe.throw(f"{doctype} {name} was saved as {doc.name}")
				inserted += 1
			out[doctype] = {"inserted": inserted, "skipped": skipped, "differs": differs}
		if dry_run:
			frappe.db.rollback()
		else:
			frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		traceback.print_exc()  # bench execute hides the message of an exception
		raise
	return out


def check(in_dir: str) -> dict:
	"""Compare the site with the folder: records missing on the site, and records that differ."""
	out = {}
	for doctype in DOCTYPES:
		with open(_file(in_dir, doctype), encoding="utf-8") as f:
			records = json.load(f)
		missing = [r["name"] for r in records if not frappe.db.exists(doctype, r["name"])]
		differs = [
			r["name"] for r in records if r["name"] not in missing and not _same(doctype, r["name"], r)
		]
		out[doctype] = {"in_file": len(records), "missing": missing, "differs": differs}
	return out
