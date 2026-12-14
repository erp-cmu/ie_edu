// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

const STAGE_ACTIONS = {
	"Syllabus Draft": [["submit_syllabus", __("Submit Syllabus"), true]],
	"Syllabus Submitted": [
		["reopen_syllabus", __("Reopen Syllabus"), false],
		["open_results", __("Open Results"), false],
	],
	"Results Draft": [
		["submit_results", __("Submit Results"), true],
		["reopen_syllabus", __("Reopen Syllabus"), false],
	],
	"Results Submitted": [
		["approve", __("Approve"), false],
		["reopen", __("Reopen Results"), false],
	],
	Approved: [["reopen", __("Reopen Results"), false]],
};

// Tools the assessment plan lists for a CLO; "1, 2" in CLOs Measured covers CLOs 1 and 2.
function planned_tools(frm, clo_number) {
	return (frm.doc.assessment_plan || [])
		.filter((r) => (r.clo_numbers || "").replace(/\s/g, "").split(",").includes(String(clo_number)))
		.map((r) => r.assessment_tool);
}

frappe.ui.form.on("TABEE Course Portfolio", {
	setup(frm) {
		frm.set_query("pi_assignment", () => ({
			filters: { curriculum: frm.doc.curriculum, academic_year: frm.doc.academic_year },
		}));
		// a CLO result can only name an exam or assignment the plan lists for that CLO
		frm.set_query("assessment_tool", "clo_results", (doc, cdt, cdn) => {
			const tools = planned_tools(frm, locals[cdt][cdn].clo_number);
			return { filters: { name: ["in", tools.length ? tools : [""]] } };
		});
	},
	refresh(frm) {
		const manager = frappe.user.has_role("EDU Manager") || frappe.user.has_role("System Manager");
		// CLOs change only in Syllabus Draft (use Reopen Syllabus); faculty save only in a draft stage
		frm.set_df_property("clos", "read_only", frm.is_new() || frm.doc.status === "Syllabus Draft" ? 0 : 1);
		const draft = frm.is_new() || ["Syllabus Draft", "Results Draft"].includes(frm.doc.status);
		frm.set_df_property("assessment_plan", "read_only", draft ? 0 : 1);
		frm.set_df_property("lecturers", "read_only", frm.doc.status === "Approved" ? 1 : 0);
		if (!manager && !["Syllabus Draft", "Results Draft"].includes(frm.doc.status)) {
			frm.disable_save();
		} else {
			frm.enable_save();
		}
		if (frm.is_new()) return;
		const coordinator = (frm.doc.lecturers || []).some((r) => r.is_coordinator && r.user === frappe.session.user);
		(STAGE_ACTIONS[frm.doc.status] || []).forEach(([method, label, coordinatorAllowed]) => {
			if (!(manager || (coordinatorAllowed && coordinator))) return;
			frm.add_custom_button(label, () => {
				const call = () => frm.call(method).then(() => frm.reload_doc());
				const run =
					method === "reopen_syllabus" && frm.doc.status === "Results Draft"
						? () =>
								frappe.confirm(
									__(
										"Send this portfolio back to Syllabus Draft so the CLOs can be changed? Results entered so far are kept; the syllabus must be submitted again."
									),
									call
								)
						: call;
				frm.is_dirty() ? frm.save().then(run) : run();
			}, __("Action"));
		});
		if (manager && frm.doc.status === "Results Draft") {
			frm.call("is_capstone").then((r) => {
				if (!r.message) return;
				frm.add_custom_button(__("Compute Capstone CLO Scores"), () =>
					frm.call("compute_capstone_scores").then((res) => {
						frm.reload_doc();
						const m = res.message;
						frappe.msgprint(
							m.pending.length
								? __("{0} score collections written. Still pending (not every round passed): {1}", [m.collections, m.pending.join(", ")])
								: __("{0} score collections written. No student is pending.", [m.collections]),
						);
					}),
				__("Action"));
			});
		}
	},
});
