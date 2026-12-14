// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("Capstone Complexity Review", {
	refresh(frm) {
		if (!frm.is_new() && frm.doc.status === "Pending") {
			frm.add_custom_button(__("Submit Review"), () =>
				(frm.is_dirty() ? frm.save() : Promise.resolve()).then(() => frm.call("submit_review").then(() => frm.reload_doc())),
			);
		}
	},
});
