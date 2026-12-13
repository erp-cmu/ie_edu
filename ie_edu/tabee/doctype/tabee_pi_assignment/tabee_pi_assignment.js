// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("TABEE PI Assignment", {
	refresh(frm) {
		if (frm.is_new()) return;
		const open = (view) =>
			frappe.set_route("query-report", "TABEE PI Map", {
				curriculum: frm.doc.curriculum,
				academic_year: frm.doc.academic_year,
				view,
			});
		frm.add_custom_button(__("PI Map"), () => open("PI Map"), __("View"));
		frm.add_custom_button(__("Course-PI Matrix"), () => open("Course-PI Matrix"), __("View"));
		frm.add_custom_button(__("Create Portfolios"), () => {
			const courses = [...new Set((frm.doc.assignments || []).map((r) => r.course))].sort();
			const d = new frappe.ui.Dialog({
				title: __("Create Course Portfolios"),
				fields: [
					{ fieldname: "semester", fieldtype: "Select", label: __("Semester"), options: "1\n2\n3", reqd: 1 },
					{
						fieldname: "courses",
						fieldtype: "MultiCheck",
						label: __("Courses offered this semester"),
						options: courses.map((c) => ({ label: c, value: c, checked: 0 })),
						columns: 3,
					},
				],
				primary_action_label: __("Create"),
				primary_action(v) {
					if (!v.courses || !v.courses.length) {
						frappe.msgprint(__("Select at least one course."));
						return;
					}
					frm.call("create_portfolios", { semester: v.semester, courses: v.courses }).then((r) => {
						d.hide();
						frappe.msgprint(__("Created {0} portfolios. Existing ones were skipped.", [r.message.length]));
					});
				},
			});
			d.show();
		});
	},
});
