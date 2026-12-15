// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("Capstone Round", {
	onload(frm) {
		// the document type of a submission is one of the round's submission types
		frm.fields_dict.submissions.grid.update_docfield_property(
			"document_type",
			"options",
			["", ...(frm.doc.submission_types || []).map((t) => t.document_type)].join("\n"),
		);
	},
	refresh(frm) {
		if (frm.is_new()) return;
		const act = (label, fn) => frm.add_custom_button(label, fn, __("Action"));
		if (frm.doc.status === "Open") {
			act(__("Record Decision"), () =>
				frm.call("decision_suggestion").then((r) => {
					const s = r.message;
					const votes = s.votes.map((v) => `${frappe.utils.escape_html(v.evaluator)}: ${v.vote || __("not given")} (${__(v.status)})`).join("<br>");
					const d = new frappe.ui.Dialog({
						title: __("Decision"),
						fields: [
							{ fieldname: "votes", fieldtype: "HTML", options: `<p>${votes || __("No committee votes yet.")}</p><p><b>${__("Majority")}: ${s.majority || __("none")}</b></p>` },
							{ fieldname: "decision", fieldtype: "Select", options: "Pass\nFail", label: __("Decision"), reqd: 1, default: s.majority },
							{ fieldname: "decided_on", fieldtype: "Date", label: __("Decided On"), default: frappe.datetime.get_today() },
							{ fieldname: "note", fieldtype: "Small Text", label: __("Note") },
						],
						primary_action_label: __("Save"),
						primary_action(v) {
							frm.call("record_decision", v).then(() => { d.hide(); frm.reload_doc(); });
						},
					});
					d.show();
				}),
			);
			act(__("Cancel Round"), () =>
				frappe.prompt(
					{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1,
					  description: __("All evaluations and complexity reviews of this round are cancelled (kept as a record). Restart the round to evaluate again, for example after changing the group's members.") },
					(v) => frm.call("cancel_round", v).then(() => frm.reload_doc()),
					__("Cancel Round"),
				),
			);
			act(__("Update Evaluations"), () =>
				frm.call("generate_evaluations").then((r) => frappe.show_alert(__("{0} added.", [r.message]))),
			);
		} else if (frm.doc.status === "Cancelled") {
			act(__("Restart Round"), () =>
				frappe.confirm(
					__("Start a new {0} round for the group with its current members, replacing this one?", [__(frm.doc.round_type)]),
					() => frm.call("restart_round").then((r) => frappe.set_route("Form", "Capstone Round", r.message)),
				),
			);
		} else {
			act(__("Clear Decision"), () => frm.call("clear_decision").then(() => frm.reload_doc()));
		}
		if (frm.doc.status === "Failed") {
			act(__("Create Re-round"), () =>
				frappe.confirm(
					__("Create a re-round of this {0} for the group, in track {1}?", [__(frm.doc.round_type), frm.doc.track || __("none")]),
					() => frm.call("create_re_round").then((r) => frappe.set_route("Form", "Capstone Round", r.message)),
				),
			);
		}
		const view = (label, doctype) =>
			frm.add_custom_button(label, () => frappe.set_route("List", doctype, { round: frm.doc.name }), __("View"));
		view(__("Evaluations"), "Capstone Evaluation");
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
