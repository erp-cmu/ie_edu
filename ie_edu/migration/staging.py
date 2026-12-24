"""Make a copy of ic2-prod safe to use: no email in or out, no calls out; on staging also no scheduled
jobs and a banner.

Run after every restore of prod's backup, before anyone logs in (the clone playbook does it):
  bench --site <site> execute ie_edu.migration.staging.make_safe
Check at any time (safe on any site; changes nothing):
  bench --site <site> execute ie_edu.migration.staging.status

make_safe runs only on a site whose own site_config.json has "ie_environment" set to "staging" or
"development", set once by hand on that server (site config survives a restore). Prod never has it,
so make_safe can never touch prod.
- Both: mute email, empty the unsent queue, turn off email accounts (sending and fetching) and webhooks.
- Staging only: pause and disable the scheduler, set the staging banner; set "host_name" in its
  site_config.json too, so links point to the staging address.
- Development keeps its scheduler (muted email and accounts off mean it cannot send or fetch) and has
  no banner.
It can be run again at any time, for example to empty the email queue before turning email on for
a short test (see docs/staging-setup.md).
"""

import os

import frappe
from frappe.installer import update_site_config
from frappe.utils.scheduler import disable_scheduler, is_scheduler_disabled

ENVIRONMENT_KEY = "ie_environment"
ENVIRONMENTS = ("staging", "development")
UNSENT = ("Not Sent", "Partially Sent", "Sending", "Error")
BANNER = "<b>STAGING</b> ({host}): a test site. Emails are not sent, and nothing entered here is kept."
BANNER_COLOR = "#f59e0b"


def _own_config() -> dict:
	"""The site's own site_config.json, without the bench-wide common_site_config.json."""
	return frappe.get_file_json(os.path.join(frappe.get_site_path(), "site_config.json"))


def make_safe() -> dict:
	conf = _own_config()
	environment = conf.get(ENVIRONMENT_KEY)
	if environment not in ENVIRONMENTS:
		# Returned, not raised: bench execute hides the message of an exception. The playbook fails on it.
		return {
			"refused": f'{frappe.local.site} has no "{ENVIRONMENT_KEY}" of {" or ".join(ENVIRONMENTS)} in '
			"its site_config.json. Nothing was changed."
		}
	staging = environment == "staging"

	update_site_config("mute_emails", 1)
	if staging:
		update_site_config("pause_scheduler", 1)
		disable_scheduler()

	frappe.db.delete("Email Queue", {"status": ["in", UNSENT]})
	frappe.db.sql(
		"""delete from `tabEmail Queue Recipient`
		where parent not in (select name from `tabEmail Queue`)"""
	)
	for account in frappe.get_all("Email Account", pluck="name"):
		frappe.db.set_value(
			"Email Account", account, {"enable_incoming": 0, "enable_outgoing": 0}, update_modified=False
		)
	for hook in frappe.get_all("Webhook", filters={"enabled": 1}, pluck="name"):
		frappe.db.set_value("Webhook", hook, "enabled", 0, update_modified=False)

	if staging:
		frappe.db.set_single_value(
			"Navbar Settings",
			{
				"announcement_widget": BANNER.format(host=conf.get("host_name") or frappe.local.site),
				"announcement_widget_color": BANNER_COLOR,
				"dismissible_announcement_widget": 0,
			},
		)
	frappe.db.commit()
	frappe.clear_cache()
	out = status()
	if staging and not conf.get("host_name"):
		out["warning"] = (
			'No "host_name" in site_config.json: links made in background jobs point to localhost.'
		)
	return out


def status() -> dict:
	frappe.local.conf = frappe.get_site_config()  # read the config as it is now on disk
	return {
		"site": frappe.local.site,
		"environment": _own_config().get(ENVIRONMENT_KEY),
		"mute_emails": bool(frappe.conf.mute_emails),
		"host_name": frappe.conf.host_name,
		"pause_scheduler": bool(frappe.conf.pause_scheduler),
		"scheduler_disabled": is_scheduler_disabled(verbose=False),
		"unsent_emails": frappe.db.count("Email Queue", {"status": ["in", UNSENT]}),
		"email_accounts_on": frappe.get_all(
			"Email Account",
			or_filters={"enable_incoming": 1, "enable_outgoing": 1},
			pluck="name",
		),
		"webhooks_on": frappe.get_all("Webhook", filters={"enabled": 1}, pluck="name"),
		"banner": bool(frappe.db.get_single_value("Navbar Settings", "announcement_widget")),
	}
