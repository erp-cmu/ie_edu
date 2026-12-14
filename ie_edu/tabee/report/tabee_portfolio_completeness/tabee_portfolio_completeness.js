// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.query_reports["TABEE Portfolio Completeness"] = {
	filters: [
		{ fieldname: "curriculum", label: __("Curriculum"), fieldtype: "Link", options: "Curriculum" },
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year" },
		{ fieldname: "semester", label: __("Semester"), fieldtype: "Select", options: "\n1\n2\n3" },
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: "\nSyllabus Draft\nSyllabus Submitted\nResults Draft\nResults Submitted\nApproved",
		},
		{ fieldname: "incomplete_only", label: __("Incomplete only"), fieldtype: "Check", default: 1 },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "missing" && data && data.missing) {
			value = `<span style="color: var(--red-600)">${value}</span>`;
		}
		return value;
	},
};
