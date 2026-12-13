// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.query_reports["TABEE Student Progress"] = {
	filters: [
		{
			fieldname: "curriculum",
			label: __("Curriculum"),
			fieldtype: "Link",
			options: "Curriculum",
			reqd: 1,
			get_query: () => ({ filters: { degree_level: "Bachelor" } }),
		},
		{
			fieldname: "student",
			label: __("Student"),
			fieldtype: "Link",
			options: "Student",
			get_query: () => ({ filters: { curriculum: frappe.query_report.get_filter_value("curriculum") } }),
		},
		{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (data && column.fieldname === "met" && data.not_met) value = `<span style="color: var(--red-600)">${value}</span>`;
		if (data && data.bold) value = `<b>${value}</b>`;
		return value;
	},
};
