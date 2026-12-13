// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.listview_settings["TABEE Course Portfolio"] = {
	onload(listview) {
		if (!(frappe.user.has_role("EDU Manager") || frappe.user.has_role("System Manager"))) return;
		listview.page.add_inner_button(__("Create Portfolios"), () => {
			const d = new frappe.ui.Dialog({
				title: __("Create Course Portfolios"),
				fields: [
					{ fieldname: "curriculum", fieldtype: "Link", options: "Curriculum", label: __("Curriculum"), reqd: 1 },
					{ fieldname: "academic_year", fieldtype: "Link", options: "Academic Year", label: __("Academic Year"), reqd: 1 },
					{ fieldname: "semester", fieldtype: "Select", options: "1\n2\n3", label: __("Semester"), reqd: 1 },
					{
						fieldname: "courses",
						fieldtype: "Table MultiSelect",
						options: "TABEE Portfolio Course Pick",
						label: __("Courses"),
						reqd: 1,
					},
				],
				primary_action_label: __("Create"),
				primary_action(v) {
					frappe
						.call("ie_edu.tabee.doctype.tabee_course_portfolio.tabee_course_portfolio.create_portfolios", {
							curriculum: v.curriculum,
							academic_year: v.academic_year,
							semester: v.semester,
							courses: v.courses.map((r) => r.course),
						})
						.then((r) => {
							d.hide();
							frappe.msgprint(__("Created {0} portfolios. Existing ones were skipped.", [r.message.length]));
							listview.refresh();
						});
				},
			});
			d.show();
		});
	},
};
