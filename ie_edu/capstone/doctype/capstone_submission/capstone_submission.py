# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime


class CapstoneSubmission(Document):
	def validate(self):
		if not (self.file or "").lower().endswith(".pdf"):
			frappe.throw(_("Upload a PDF file."))
		if not self.file.startswith("/private/"):
			frappe.throw(
				_("Upload the file as private: capstone files are served only to staff and evaluators.")
			)
		if self.is_new() or self.has_value_changed("file"):
			self.uploaded_by, self.uploaded_on = frappe.session.user, now_datetime()
			self.compress_status, self.compressed_size, self.compress_note = "Pending", None, None
			self.original_size = frappe.db.get_value("File", {"file_url": self.file}, "file_size")
