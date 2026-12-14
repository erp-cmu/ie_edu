// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("Capstone Evaluation", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.status === "Pending") {
			frm.add_custom_button(__("Submit Evaluation"), () =>
				(frm.is_dirty() ? frm.save() : Promise.resolve()).then(() => frm.call("submit_evaluation").then(() => frm.reload_doc())),
			);
		} else if (frm.doc.status === "Submitted") {
			frm.add_custom_button(__("Reopen"), () => frm.call("reopen").then(() => frm.reload_doc()));
		}
	},
});
