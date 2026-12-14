"""The frontend page served at /edu/... (the Vue app built from `frontend/`).

Pages open from a link token and need no login; a logged-in user also gets a CSRF token for POST calls.
"""

import frappe

no_cache = 1


def get_context(context):
	context.no_cache = 1
	context.csrf_token = frappe.sessions.get_csrf_token() if frappe.session.user != "Guest" else ""
