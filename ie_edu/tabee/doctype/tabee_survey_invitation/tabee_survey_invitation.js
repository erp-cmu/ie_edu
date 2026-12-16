// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("TABEE Survey Invitation", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.status === "Responded") return;
		if (frm.doc.status === "Sent") frm.add_custom_button(__("Show Link"), () => ie_edu.survey.get_links([frm.doc.name]));
		frm.add_custom_button(frm.doc.status === "Sent" ? __("Send New Link") : __("Send Link"), () =>
			ie_edu.survey.send_links([frm.doc.name], () => frm.reload_doc()),
		);
	},
});
