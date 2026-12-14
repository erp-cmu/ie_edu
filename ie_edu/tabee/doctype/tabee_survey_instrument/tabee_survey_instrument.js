// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("TABEE Survey Instrument", {
	refresh(frm) {
		if (frm.is_new()) return;
		const year = frappe.defaults.get_user_default("academic_year");
		frm.add_custom_button(__("Fill Questions from PI Assignment"), () => {
			frappe.prompt(
				{ fieldname: "academic_year", fieldtype: "Link", options: "Academic Year", label: __("Academic Year"), reqd: 1, default: year },
				(v) =>
					frm.call("fill_questions", v).then((r) => {
						frm.reload_doc();
						frappe.show_alert(__("Added {0} questions.", [r.message]));
					}),
				__("Fill Questions"),
			);
		}, __("Action"));
		if (frm.doc.run_in_system) {
			frm.add_custom_button(__("Invite Students"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Invite Students"),
					fields: [
						{ fieldname: "academic_year", fieldtype: "Link", options: "Academic Year", label: __("Academic Year"), reqd: 1, default: year,
						  onchange() { const y = parseInt(d.get_value("academic_year")); if (y) d.set_value("year_admitted", y - 3); } },
						{ fieldname: "year_admitted", fieldtype: "Int", label: __("Year Admitted"), reqd: 1,
						  description: __("Active students of {0} admitted in this year are invited. Delete any invitation you do not need.", [frm.doc.curriculum]) },
					],
					primary_action_label: __("Invite"),
					primary_action(v) {
						frm.call("invite_students", v).then((r) => {
							d.hide();
							const m = r.message;
							frappe.msgprint(__("{0} students found: {1} invited, {2} already invited.", [m.students, m.created, m.skipped]));
						});
					},
				});
				d.show();
				d.fields_dict.academic_year.df.onchange();
			}, __("Action"));
		}
		const list = (doctype) => frappe.set_route("List", doctype, { instrument: frm.doc.name });
		if (frm.doc.run_in_system) {
			frm.add_custom_button(__("Invitations"), () => list("TABEE Survey Invitation"), __("View"));
			frm.add_custom_button(__("Responses"), () => list("TABEE Survey Response"), __("View"));
		}
		frm.add_custom_button(__("Indirect Assessments"), () => list("TABEE Indirect Assessment"), __("View"));
	},
});
