"""Who a committee member, evaluator or reviewer is: the role decides the DocType of the person."""

import frappe
from frappe import _

ROLE_TYPE = {
	"Departmental Committee": "IE Faculty",
	"Advisor": "IE Faculty",
	"External Committee": "Capstone External Evaluator",
	"Student": "Student",
}
NAME_FIELD = {
	"IE Faculty": "full_name_th",
	"Capstone External Evaluator": "full_name",
	"Student": "full_name_th",
}
EMAIL_FIELD = {"IE Faculty": "primary_email", "Capstone External Evaluator": "email", "Student": "email"}


def type_for(role: str) -> str:
	if role not in ROLE_TYPE:
		frappe.throw(_("Unknown role {0}.").format(role))
	return ROLE_TYPE[role]


def person_name(doctype: str, name: str | None) -> str | None:
	return frappe.db.get_value(doctype, name, NAME_FIELD[doctype]) if name else None


def fixed_after_creation(doc, fields: tuple[str, ...]) -> None:
	"""Refuse changes to fields that are set when the record is generated (who evaluates what)."""
	if doc.is_new():
		return
	before = doc.get_doc_before_save()
	if not before:
		return
	for field in fields:
		if doc.get(field) != before.get(field):
			frappe.throw(
				_("{0} cannot be changed after the record is created.").format(_(doc.meta.get_label(field))),
				title=_("Not allowed"),
			)
