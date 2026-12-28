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

The users with the EDU Manager role profile are listed in edu_managers.json. load gives them the profile;
it never creates a user, and it leaves alone (and lists under "by_hand") a user who would lose other roles.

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

MANAGER_PROFILE = "IE Curriculum Admin"  # role profile: EDU Manager + Employee (fixtures/)
MANAGERS = "EDU Managers"  # key in the results and the manifest
MANAGERS_FILE = "edu_managers.json"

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


def _managers() -> list[str]:
	return sorted(
		frappe.get_all(
			"User Role Profile",
			filters={"parenttype": "User", "role_profile": MANAGER_PROFILE},
			pluck="parent",
		)
	)


def _read_managers(in_dir: str) -> list[str]:
	path = os.path.join(in_dir, MANAGERS_FILE)
	if not os.path.exists(path):  # exported before 2026-12-28
		return []
	with open(path, encoding="utf-8") as f:
		return json.load(f)


def _assign_managers(users: list[str]) -> dict:
	out = {"assigned": [], "skipped": 0, "no_user": [], "by_hand": []}
	current = set(_managers())
	for name in users:
		if name in current:
			out["skipped"] += 1
			continue
		if not frappe.db.exists("User", name):
			out["no_user"].append(name)
			continue
		user = frappe.get_doc("User", name)
		# Saving a user with role profiles drops every role that is not in one of them.
		profiles = [p.role_profile for p in user.role_profiles] + [MANAGER_PROFILE]
		kept = {r.role for p in profiles for r in frappe.get_doc("Role Profile", p).roles}
		if {r.role for r in user.roles} - kept:
			out["by_hand"].append(name)
			continue
		user.append("role_profiles", {"role_profile": MANAGER_PROFILE})
		user.save(ignore_permissions=True)
		out["assigned"].append(name)
	return out


def set_managers(users: list[str]) -> dict:
	"""Give users the EDU Manager role profile on ic2-dev, before an export."""
	out = _assign_managers(users)
	frappe.db.commit()
	return out


def export(out_dir: str) -> dict:
	os.makedirs(out_dir, exist_ok=True)
	counts = {}
	for doctype in DOCTYPES:
		names = frappe.get_all(doctype, order_by="name asc", pluck="name")
		records = [{"name": n, **_body(frappe.get_doc(doctype, n))} for n in names]
		with open(_file(out_dir, doctype), "w", encoding="utf-8") as f:
			json.dump(records, f, ensure_ascii=False, indent=1)
		counts[doctype] = len(records)
	managers = _managers()
	with open(os.path.join(out_dir, MANAGERS_FILE), "w", encoding="utf-8") as f:
		json.dump(managers, f, indent=1)
	counts[MANAGERS] = len(managers)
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
		out[MANAGERS] = _assign_managers(_read_managers(in_dir))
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
	managers = _read_managers(in_dir)
	current = set(_managers())
	out[MANAGERS] = {"in_file": len(managers), "missing": [u for u in managers if u not in current]}
	return out
