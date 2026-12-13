// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("TABEE Assessment Policy", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Copy to Another Year"), () => {
			frappe.prompt(
				{ fieldname: "academic_year", fieldtype: "Link", options: "Academic Year", label: __("Academic Year"), reqd: 1 },
				(v) =>
					frappe
						.call("ie_edu.tabee.doctype.tabee_assessment_policy.tabee_assessment_policy.copy_to_year", {
							policy: frm.doc.name,
							academic_year: v.academic_year,
						})
						.then((r) => frappe.set_route("Form", "TABEE Assessment Policy", r.message)),
				__("Copy Policy")
			);
		});
	},
});
