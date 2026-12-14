// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.query_reports["Capstone Advisor Load"] = {
	filters: [
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year", reqd: 1 },
		{ fieldname: "semester", label: __("Semester"), fieldtype: "Select", options: "\n1\n2\n3" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "groups" && data && data.over) value = `<span class="text-danger bold">${value}</span>`;
		return value;
	},
};
