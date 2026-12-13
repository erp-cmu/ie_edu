// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

const STAGE_ACTIONS = {
	"Syllabus Draft": [["submit_syllabus", __("Submit Syllabus"), true]],
	"Syllabus Submitted": [
		["open_results", __("Open Results"), false],
		["reopen", __("Reopen Syllabus"), false],
	],
	"Results Draft": [["submit_results", __("Submit Results"), true]],
	"Results Submitted": [
		["approve", __("Approve"), false],
		["reopen", __("Reopen Results"), false],
	],
	Approved: [["reopen", __("Reopen Results"), false]],
};

frappe.ui.form.on("TABEE Course Portfolio", {
	refresh(frm) {
		if (frm.is_new()) return;
		const manager = frappe.user.has_role("EDU Manager") || frappe.user.has_role("System Manager");
		const coordinator = (frm.doc.lecturers || []).some((r) => r.is_coordinator && r.user === frappe.session.user);
		(STAGE_ACTIONS[frm.doc.status] || []).forEach(([method, label, coordinatorAllowed]) => {
			if (!(manager || (coordinatorAllowed && coordinator))) return;
			frm.add_custom_button(label, () => {
				const run = () => frm.call(method).then(() => frm.reload_doc());
				frm.is_dirty() ? frm.save().then(run) : run();
			}, __("Status"));
		});
	},
});
