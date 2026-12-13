// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("Access Link", {
	refresh(frm) {
		if (!frm.doc.revoked) {
			frm.add_custom_button(__("Extend 14 days"), () => {
				frm.set_value("expires_on", frappe.datetime.add_days(frappe.datetime.now_datetime(), 14));
				frm.save();
			});
			frm.add_custom_button(__("Revoke"), () => {
				frappe.confirm(__("Revoke this link? It will stop working at once."), () => {
					frm.set_value("revoked", 1);
					frm.save();
				});
			});
		}
	},
});
