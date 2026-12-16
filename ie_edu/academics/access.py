"""One-time / temporary links that open a single form without logging in.

A link carries a random token. Access Link stores its SHA-256 hash, used to check each visit, and a copy
encrypted with the site's key (frappe.utils.password.encrypt; the key is in site_config.json), so staff
who can open the record behind a link can show it again (`reveal`). Each time a link is shown it is
logged on the Access Link (who and when). Guest-allowed APIs call `get_link(token, purpose)` on every
request and work only on the link's reference document.
"""

import hashlib
import secrets

import frappe
from frappe import _
from frappe.utils import add_days, get_url, getdate, now_datetime
from frappe.utils.password import decrypt, encrypt

DEFAULT_DAYS = 14

# Frontend route for each purpose; the token is appended.
ROUTES = {
	"Faculty Form": "/edu/faculty/",
	"Capstone Evaluation": "/edu/capstone/",
	"Exit Survey": "/edu/survey/",
}


THAI_MONTHS = "ม.ค. ก.พ. มี.ค. เม.ย. พ.ค. มิ.ย. ก.ค. ส.ค. ก.ย. ต.ค. พ.ย. ธ.ค.".split()


def thai_date(value) -> str:
	"""29 ธ.ค. 2569: a date as staff write it in messages (Buddhist year)."""
	d = getdate(value)
	return f"{d.day} {THAI_MONTHS[d.month - 1]} {d.year + 543}"


def _hash(token: str) -> str:
	return hashlib.sha256(token.encode()).hexdigest()


def create_link(
	purpose: str,
	reference_doctype: str,
	reference_name: str,
	*,
	user: str | None = None,
	email: str | None = None,
	recipient_name: str | None = None,
	stage: str | None = None,
	days: int = DEFAULT_DAYS,
	single_use: bool = False,
) -> str:
	"""Create an Access Link and return its full URL. The token is stored hashed and encrypted, never
	in plain text."""
	if purpose not in ROUTES:
		frappe.throw(_("Unknown access link purpose: {0}").format(purpose))
	token = secrets.token_urlsafe(32)
	frappe.get_doc(
		{
			"doctype": "Access Link",
			"purpose": purpose,
			"reference_doctype": reference_doctype,
			"reference_name": reference_name,
			"user": user,
			"email": email or (frappe.db.get_value("User", user, "email") if user else None),
			"recipient_name": recipient_name or (frappe.utils.get_fullname(user) if user else None),
			"stage": stage,
			"expires_on": add_days(now_datetime(), days),
			"single_use": 1 if single_use else 0,
			"token_hash": _hash(token),
			"token_encrypted": encrypt(token),
		}
	).insert(ignore_permissions=True)
	return get_url(ROUTES[purpose] + token)


def get_link(token: str, purpose: str, *, touch: bool = True):
	"""Return the valid Access Link for `token`, or raise PermissionError with a reason."""
	if not token or len(token) > 100:
		raise frappe.PermissionError(_("This link is not valid."))
	name = frappe.db.get_value("Access Link", {"token_hash": _hash(token), "purpose": purpose})
	if not name:
		raise frappe.PermissionError(_("This link is not valid."))
	link = frappe.get_doc("Access Link", name)
	if link.revoked:
		raise frappe.PermissionError(_("This link has been revoked. Please contact the staff."))
	if link.expires_on and now_datetime() > link.expires_on:
		raise frappe.PermissionError(_("This link has expired. Please contact the staff for a new one."))
	if link.single_use and link.used_on:
		raise frappe.PermissionError(_("This link has already been used."))
	if touch:
		frappe.db.set_value("Access Link", name, "last_opened_on", now_datetime(), update_modified=False)
	return link


def mark_used(link) -> None:
	"""Close a single-use link after its form is submitted."""
	frappe.db.set_value("Access Link", link.name, "used_on", now_datetime(), update_modified=False)


def revoke_links(reference_doctype: str, reference_name: str, stage: str | None = None) -> int:
	"""Revoke every open link to a document (optionally one stage); returns how many."""
	filters = {"reference_doctype": reference_doctype, "reference_name": reference_name, "revoked": 0}
	if stage:
		filters["stage"] = stage
	names = frappe.get_all("Access Link", filters=filters, pluck="name")
	for name in names:
		frappe.db.set_value("Access Link", name, "revoked", 1)
	return len(names)


def open_links(filters: dict) -> list:
	"""The links matching `filters` that still work: not revoked, not expired and, if single-use,
	not used yet. Newest first."""
	now = now_datetime()
	rows = frappe.get_all(
		"Access Link",
		{**filters, "revoked": 0},
		[
			"name",
			"purpose",
			"reference_doctype",
			"reference_name",
			"stage",
			"expires_on",
			"single_use",
			"used_on",
			"token_encrypted",
			"recipient_name",
			"email",
		],
		order_by="creation desc",
	)
	return [r for r in rows if (not r.expires_on or r.expires_on > now) and not (r.single_use and r.used_on)]


def reveal(link) -> str | None:
	"""The URL of an open link (a row from `open_links`), logged on the Access Link as viewed by the
	current user. None for a link created before tokens were stored encrypted: send a new one.
	The caller checks that the user may open the record behind the link."""
	if not link.token_encrypted:
		return None
	url = get_url(ROUTES[link.purpose] + decrypt(link.token_encrypted))
	frappe.get_doc("Access Link", link.name).add_comment(
		"Info", _("Link shown to {0}").format(frappe.session.user)
	)
	return url
