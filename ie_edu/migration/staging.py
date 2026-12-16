"""Make a staging copy of ic2-prod safe to use: no email, no scheduled jobs, no calls out, a banner.

Run right after restoring prod's backup, before anyone logs in, and again after every reset:
  bench --site ic2-stage execute ie_edu.migration.staging.make_safe
Check at any time (safe on any site; changes nothing):
  bench --site <site> execute ie_edu.migration.staging.status

make_safe refuses to run on a site that is not in STAGING_SITES, so it can never touch prod.
It can be run again at any time, for example to empty the email queue before turning email on for
a short test (see docs/redesign-plan.md, "Staging (ic2-stage)").
"""

import frappe
from frappe.installer import update_site_config
from frappe.utils.scheduler import disable_scheduler, is_scheduler_disabled

STAGING_SITES = {"ic2-stage": "https://ic2-stage.iecmu.com"}
UNSENT = ("Not Sent", "Partially Sent", "Sending", "Error")
BANNER = "<b>STAGING (ic2-stage)</b>: a test site. Emails are not sent, and nothing entered here is kept."
BANNER_COLOR = "#f59e0b"


def make_safe() -> dict:
	site = frappe.local.site
	if site not in STAGING_SITES:
		# Returned, not raised: bench execute hides the message of an exception.
		return {"refused": f"{site} is not a staging site ({', '.join(STAGING_SITES)}). Nothing was changed."}

	update_site_config("mute_emails", 1)
	update_site_config("pause_scheduler", 1)
	update_site_config("host_name", STAGING_SITES[site])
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

	frappe.db.set_single_value(
		"Navbar Settings",
		{
			"announcement_widget": BANNER,
			"announcement_widget_color": BANNER_COLOR,
			"dismissible_announcement_widget": 0,
		},
	)
	frappe.db.commit()
	frappe.clear_cache()
	return status()


def status() -> dict:
	frappe.local.conf = frappe.get_site_config()  # read the config as it is now on disk
	return {
		"site": frappe.local.site,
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
