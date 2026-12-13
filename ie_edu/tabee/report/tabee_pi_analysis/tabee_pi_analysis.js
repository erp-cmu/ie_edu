// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.query_reports["TABEE PI Analysis"] = {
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
			fieldname: "method",
			label: __("Method"),
			fieldtype: "Select",
			options: "\nPooled\nAverage of CLOs\nWeakest CLO\nAll methods",
			description: __("Blank: the year's default method"),
		},
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (data && column.fieldname.endsWith("_result") && data[column.fieldname.replace("_result", "_failed")]) {
			value = `<span style="color: var(--red-600)">${value}</span>`;
		}
		return value;
	},
};
