app_name = "ie_edu"
app_title = "IE EDU"
app_publisher = "IE"
app_description = "EDU"
app_email = "ie@example.com"
app_license = "mit"

# Apps
# ------------------

required_apps = ["ie_custom"]

# Each item in the list will be shown as an app in the apps page
# The v16 desk shows one tile per app (only the first entry is read).
# The tile opens IE Undergrad; the dock (ie_edu/dock) switches to IE Grad.
# The route names a sidebar ("shell") before the page: /desk/<sidebar>/<page>
add_to_apps_screen = [
	{
		"name": "ie_edu",
		"logo": "/assets/ie_edu/edu_ie_logo.png",
		"title": "IE EDU",
		"route": "/desk/tabee/tabee-course-portfolio",
		"has_permission": "ie_edu.permissions.has_app_permission",
	},
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/ie_edu/css/ie_edu.css"
app_include_js = "/assets/ie_edu/js/survey_links.js"

# The frontend (built from frontend/ into www/edu.html): every /edu/... path is one Vue app.
website_route_rules = [{"from_route": "/edu/<path:app_path>", "to_route": "edu"}]

# include js, css files in header of web template
# web_include_css = "/assets/ie_edu/css/ie_edu.css"
# web_include_js = "/assets/ie_edu/js/ie_edu.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "ie_edu/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "ie_edu/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "ie_edu.utils.jinja_methods",
# 	"filters": "ie_edu.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "ie_edu.install.before_install"
after_install = "ie_edu.setup.after_install"

# Uninstallation
# ------------

# before_uninstall = "ie_edu.uninstall.before_uninstall"
# after_uninstall = "ie_edu.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "ie_edu.utils.before_app_install"
# after_app_install = "ie_edu.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "ie_edu.utils.before_app_uninstall"
# after_app_uninstall = "ie_edu.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "ie_edu.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "ie_edu.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# PDF compression runs site-wide from ie_custom (ie_custom.pdf_compress).

# scheduler_events = {
# 	"all": [
# 		"ie_edu.tasks.all"
# 	],
# 	"daily": [
# 		"ie_edu.tasks.daily"
# 	],
# 	"hourly": [
# 		"ie_edu.tasks.hourly"
# 	],
# 	"weekly": [
# 		"ie_edu.tasks.weekly"
# 	],
# 	"monthly": [
# 		"ie_edu.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "ie_edu.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "ie_edu.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "ie_edu.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "ie_edu.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["ie_edu.utils.before_request"]
# after_request = ["ie_edu.utils.after_request"]

# Job Events
# ----------
# before_job = ["ie_edu.utils.before_job"]
# after_job = ["ie_edu.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"ie_edu.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

# Role Profile "IE Curriculum Admin" (EDU Manager), imported on migrate from fixtures/.
fixtures = [{"dt": "Role Profile", "filters": [["name", "in", ["IE Curriculum Admin"]]]}]

permission_query_conditions = {
	"TABEE Course Portfolio": "ie_edu.tabee.permissions.portfolio_query",
	"TABEE Score Collection": "ie_edu.tabee.permissions.score_collection_query",
}

has_permission = {
	"TABEE Course Portfolio": "ie_edu.tabee.permissions.portfolio_has_permission",
	"TABEE Score Collection": "ie_edu.tabee.permissions.score_collection_has_permission",
}
