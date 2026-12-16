// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

const ROUND_TYPES = "Proposal\nProgressive\nFinal";

const show_evaluator_links = (rows, round_type, empty) =>
	ie_edu.links.show({
		title: __("{0} Evaluator Links ({1})", [rows.length, round_type]),
		columns: [
			{ key: "evaluator", label: __("Code") },
			{ key: "evaluator_name", label: __("Evaluator") },
			{ key: "roles", label: __("Role") },
			{ key: "groups", label: __("Groups") },
			{ key: "expires", label: __("Expires") },
		],
		rows,
		empty,
	});

frappe.ui.form.on("Capstone Project Track", {
	setup(frm) {
		frm.set_query("group", "projects", () => ({
			filters: {
				curriculum: frm.doc.curriculum,
				academic_year: frm.doc.academic_year,
				semester: frm.doc.semester,
				status: ["!=", "Withdrawn"],
			},
		}));
	},
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Create Rounds"), () =>
			frappe.prompt(
				{ fieldname: "round_type", fieldtype: "Select", options: ROUND_TYPES, label: __("Round"), reqd: 1 },
				(v) =>
					frm.call("create_rounds", v).then((r) =>
						frappe.show_alert(__("{0} rounds created; projects that already have this round were skipped.", [r.message])),
					),
				__("Create Rounds"),
			), __("Action"));
		frm.add_custom_button(__("Send Evaluator Links"), () =>
			frappe.prompt(
				[
					{ fieldname: "round_type", fieldtype: "Select", options: ROUND_TYPES, label: __("Round"), reqd: 1 },
					ie_edu.links.send_field(__("evaluators")),
					{ fieldname: "days", fieldtype: "Int", label: __("Valid for (days)"), default: 14, reqd: 1 },
				],
				(v) =>
					frappe
						.call("ie_edu.capstone.sheet.send_links", {
							track: frm.doc.name,
							round_type: v.round_type,
							days: v.days,
							email: ie_edu.links.wants_email(v),
						})
						.then((r) =>
							show_evaluator_links(
								r.message || [],
								v.round_type,
								__("No links created: nobody has a pending evaluation in these rounds."),
							),
						),
				__("One link per evaluator for this run and round. Earlier links for it stop working."),
			), __("Action"));
		frm.add_custom_button(__("Rounds"), () => frappe.set_route("List", "Capstone Round", { track: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Evaluator Links"), () =>
			frappe.prompt(
				{ fieldname: "round_type", fieldtype: "Select", options: ROUND_TYPES, label: __("Round"), reqd: 1 },
				(v) =>
					frappe
						.call("ie_edu.capstone.sheet.get_links", { track: frm.doc.name, round_type: v.round_type })
						.then((r) =>
							show_evaluator_links(
								r.message || [],
								v.round_type,
								__("No working links: nobody with a pending evaluation in these rounds has an open link."),
							),
						),
				__("Show Evaluator Links"),
			), __("View"));
	},
});

// Committee rows: the role decides whether Member is an IE Faculty or an External Evaluator.
frappe.ui.form.on("Capstone Committee Member", {
	committee_add(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		frappe.model.set_value(cdt, cdn, "member_type", row.role === "External Committee" ? "Capstone External Evaluator" : "IE Faculty");
	},
	role(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		frappe.model.set_value(cdt, cdn, "member_type", row.role === "External Committee" ? "Capstone External Evaluator" : "IE Faculty");
		frappe.model.set_value(cdt, cdn, "member", null);
		frappe.model.set_value(cdt, cdn, "member_name", null);
	},
});
