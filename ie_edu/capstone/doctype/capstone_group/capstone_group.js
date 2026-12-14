// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.ui.form.on("Capstone Group", {
	setup(frm) {
		frm.set_query("student", "members", () => ({ filters: { curriculum: frm.doc.curriculum, status: "Active" } }));
		frm.set_query("section", "members", () => ({
			filters: { name: ["in", (frm.doc.sections || []).map((s) => s.section)] },
		}));
	},
	refresh(frm) {
		// Forming: edit members freely. Confirmed: members change only through the actions, so every
		// change is recorded on its row.
		const locked = !frm.is_new() && frm.doc.status !== "Forming";
		const grid = frm.fields_dict.members.grid;
		grid.cannot_add_rows = locked;
		grid.cannot_delete_rows = locked;
		frm.fields_dict.members.grid.update_docfield_property("student", "read_only", locked ? 1 : 0);
		frm.refresh_field("members");
		frm.set_df_property(
			"members",
			"description",
			locked ? __("Use Action → Add Member or Remove Member; each change is recorded on the member's row.") : "",
		);
		if (frm.is_new()) return;
		if (locked) {
			frm.add_custom_button(__("Add Member"), () =>
				frappe.prompt(
					[
						{ fieldname: "student", fieldtype: "Link", options: "Student", label: __("Student"), reqd: 1,
						  get_query: () => ({ filters: { curriculum: frm.doc.curriculum, status: "Active" } }) },
						{ fieldname: "section", fieldtype: "Select", label: __("Section"),
						  options: (frm.doc.sections || []).map((s) => s.section), default: (frm.doc.sections || [])[0]?.section },
						{ fieldname: "reason", fieldtype: "Data", label: __("Reason"), reqd: 1 },
						{ fieldname: "added_on", fieldtype: "Date", label: __("Added On"), default: frappe.datetime.get_today() },
					],
					(v) => frm.call("add_member", v).then(() => frm.reload_doc()),
					__("Add Member"),
				), __("Action"));
			const active = (frm.doc.members || []).filter((m) => m.status !== "Removed");
			if (active.length) {
				frm.add_custom_button(__("Remove Member"), () =>
					frappe.prompt(
						[
							{ fieldname: "student", fieldtype: "Select", label: __("Student"), reqd: 1,
							  options: active.map((m) => ({ value: m.student, label: `${m.student} ${m.student_name || ""}` })) },
							{ fieldname: "reason", fieldtype: "Data", label: __("Reason"), reqd: 1, description: __("For example: withdrawn, moved to another group") },
							{ fieldname: "removed_on", fieldtype: "Date", label: __("Removed On"), default: frappe.datetime.get_today() },
						],
						(v) => frm.call("remove_member", v).then(() => frm.reload_doc()),
						__("Remove Member"),
					), __("Action"));
			}
		}
		frm.add_custom_button(__("Rounds"), () => frappe.set_route("List", "Capstone Round", { group: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Complexity Reviews"), () =>
			frappe.set_route("List", "Capstone Complexity Review", { group: frm.doc.name }), __("View"));
	},
});
