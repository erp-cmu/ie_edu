// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("Capstone Plan", {
	setup(frm) {
		frm.set_query("pi", "clos", () => ({ filters: { curriculum: frm.doc.curriculum } }));
	},
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Copy to Another Year"), () => {
			frappe.prompt(
				{ fieldname: "academic_year", fieldtype: "Link", options: "Academic Year", label: __("Academic Year"), reqd: 1 },
				(v) =>
					frappe
						.call("ie_edu.capstone.doctype.capstone_plan.capstone_plan.copy_to_year", {
							plan: frm.doc.name,
							academic_year: v.academic_year,
						})
						.then((r) => frappe.set_route("Form", "Capstone Plan", r.message)),
				__("Copy Plan"),
			);
		}, __("Action"));
		frm.add_custom_button(__("Fill Course Portfolio"), () => {
			frappe.prompt(
				{
					fieldname: "portfolio",
					fieldtype: "Link",
					options: "TABEE Course Portfolio",
					label: __("Portfolio"),
					reqd: 1,
					get_query: () => ({
						filters: { course: frm.doc.course, curriculum: frm.doc.curriculum, academic_year: frm.doc.academic_year },
					}),
					description: __("Copies the CLOs and sets the assessment plan to Capstone Tools, 100%. The portfolio must be in Syllabus Draft."),
				},
				(v) => frm.call("fill_portfolio", v).then(() => frappe.set_route("Form", "TABEE Course Portfolio", v.portfolio)),
				__("Fill Course Portfolio"),
			);
		}, __("Action"));
	},
});
