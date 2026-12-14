// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.query_reports["Capstone Complex Problem Check"] = {
	filters: [
		{ fieldname: "curriculum", label: __("Curriculum"), fieldtype: "Link", options: "Curriculum", reqd: 1 },
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year", reqd: 1 },
		{ fieldname: "semester", label: __("Semester"), fieldtype: "Select", options: "\n1\n2\n3" },
	],
};
