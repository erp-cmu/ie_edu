// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.query_reports["TABEE PI Map"] = {
	filters: [
		{
			fieldname: "curriculum",
			label: __("Curriculum"),
			fieldtype: "Link",
			options: "Curriculum",
			reqd: 1,
			get_query: () => ({ filters: { degree_level: "Bachelor" } }),
		},
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year", reqd: 1 },
		{
			fieldname: "view",
			label: __("View"),
			fieldtype: "Select",
			options: "PI Map\nCourse-PI Matrix",
			default: "PI Map",
			reqd: 1,
		},
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "check" && data && data.check) {
			value = `<span style="color: var(--red-600)">${value}</span>`;
		}
		if (data && data.bold) value = `<b>${value}</b>`;
		return value;
	},
};
