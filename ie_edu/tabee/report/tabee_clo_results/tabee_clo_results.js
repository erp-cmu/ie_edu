// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.query_reports["TABEE CLO Results"] = {
	filters: [
		{
			fieldname: "curriculum",
			label: __("Curriculum"),
			fieldtype: "Link",
			options: "Curriculum",
			reqd: 1,
		},
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year", reqd: 1 },
		{ fieldname: "course", label: __("Course"), fieldtype: "Link", options: "Course" },
		{ fieldname: "semester", label: __("Semester"), fieldtype: "Select", options: "\n1\n2\n3" },
		{ fieldname: "submitted_only", label: __("Submitted results only"), fieldtype: "Check" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (data && column.fieldname === "result" && data.below) value = `<span style="color: var(--red-600)">${value}</span>`;
		if (data && data.bold) value = `<b>${value}</b>`;
		return value;
	},
};
