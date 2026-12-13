// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.query_reports["TABEE Mapping Change"] = {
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
			fieldname: "source",
			label: __("Source"),
			fieldtype: "Select",
			options: "Portfolios\nPI Assignment",
			default: "Portfolios",
			reqd: 1,
		},
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (data && data.changed && (column.fieldname === "added" || column.fieldname === "removed")) {
			value = `<b>${value}</b>`;
		}
		return value;
	},
};
