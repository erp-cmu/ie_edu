// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("TABEE Indirect Assessment", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.docstatus !== 0) return;
		if (frm.doc.source === "In-system") {
			frm.add_custom_button(__("Fill from Responses"), () =>
				frm.call("fill_from_responses").then((r) => {
					frm.reload_doc();
					frappe.show_alert(__("{0} responses averaged.", [r.message]));
				}),
			);
		} else {
			frm.add_custom_button(__("Add PIs from PI Assignment"), () =>
				frm.call("add_items_from_assignment").then((r) => {
					frm.reload_doc();
					frappe.show_alert(__("Added {0} PIs.", [r.message]));
				}),
			);
		}
	},
	instrument(frm) {
		if (!frm.doc.instrument) return;
		frappe.db.get_value("TABEE Survey Instrument", frm.doc.instrument, "run_in_system").then((r) =>
			frm.set_value("source", r.message.run_in_system ? "In-system" : "Manual"),
		);
	},
});
