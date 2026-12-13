// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("Registrar Student Import", {
	refresh(frm) {
		if (frm.is_new() || !frm.doc.file) return;
		frm.add_custom_button(__("Preview"), () => {
			frm.call({ doc: frm.doc, method: "preview", freeze: true }).then(() => frm.reload_doc());
		});
		if (frm.doc.status === "Previewed") {
			frm.add_custom_button(
				__("Import"),
				() => {
					frappe.confirm(
						__("Create {0} and update {1} students?", [frm.doc.new_students, frm.doc.updated_students]),
						() => frm.call({ doc: frm.doc, method: "run_import", freeze: true }).then(() => frm.reload_doc())
					);
				}
			).addClass("btn-primary");
		}
	},
});
