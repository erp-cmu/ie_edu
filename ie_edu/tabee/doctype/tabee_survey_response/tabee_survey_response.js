// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("TABEE Survey Response", {
	refresh(frm) {
		if (!frm.is_new()) frm.disable_save();
		if (frm.is_new()) frm.add_custom_button(__("Load Questions"), () => frm.trigger("load_questions"));
	},
	instrument(frm) {
		if (!(frm.doc.answers || []).length) frm.trigger("load_questions");
	},
	load_questions(frm) {
		if (!frm.doc.instrument) return frappe.msgprint(__("Choose the instrument first."));
		frappe.db.get_doc("TABEE Survey Instrument", frm.doc.instrument).then((inst) => {
			frm.clear_table("answers");
			(inst.questions || []).forEach((q, i) =>
				frm.add_child("answers", { question_no: i + 1, pi: q.pi, question: q.question_th }),
			);
			frm.refresh_field("answers");
		});
	},
});
