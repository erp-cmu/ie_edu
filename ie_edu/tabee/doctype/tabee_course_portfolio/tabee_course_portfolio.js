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

// Results 2: the grade distribution per section as a table, drawn from the stored JSON.
function render_grade_table(frm) {
	const field = frm.get_field("grade_table");
	if (!field) return;
	const dist = frm.doc.grade_distribution ? JSON.parse(frm.doc.grade_distribution) : null;
	if (!dist) {
		field.$wrapper.html(`<p class="text-muted small">${__("Filled in when grades are saved.")}</p>`);
		return;
	}
	const esc = frappe.utils.escape_html;
	const fmt = (v) => (v === null || v === undefined ? "-" : Number(v).toFixed(2));
	const head = [__("Section"), ...dist.grades, __("Total"), __("Average Grade")]
		.map((h, i) => `<th class="${i ? "text-center" : ""}">${esc(String(h))}</th>`)
		.join("");
	const row = (s) => {
		const total = s.section === "Total";
		const cells = [
			`<td>${esc(total ? __("Total") : s.section)}</td>`,
			...dist.grades.map((g) => `<td class="text-center">${s.counts[g] ?? 0}</td>`),
			`<td class="text-center">${s.total}</td>`,
			`<td class="text-center">${fmt(s.average)}</td>`,
		].join("");
		return `<tr${total ? ' style="font-weight:600"' : ""}>${cells}</tr>`;
	};
	field.$wrapper.html(`
		<div class="table-responsive">
			<table class="table table-bordered table-sm" style="width:auto;min-width:50%">
				<thead><tr>${head}</tr></thead>
				<tbody>${[...dist.sections, dist.overall].map(row).join("")}</tbody>
			</table>
		</div>`);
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
		render_grade_table(frm);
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
		// university forms as Word, filled from the portfolio as it is now (save first)
		[
			["1", __("TABEE_1 Course Syllabus")],
			["2", __("TABEE_2 Course Assessment")],
		].forEach(([form, label]) =>
			frm.add_custom_button(label, () => {
				const open = () =>
					window.open(
						`/api/method/ie_edu.tabee.word.download?${new URLSearchParams({ portfolio: frm.doc.name, form })}`
					);
				frm.is_dirty() ? frm.save().then(open) : open();
			}, __("Download Word"))
		);
		frm.add_custom_button(__("Faculty Links"), () =>
			frappe.prompt(
				{
					fieldname: "stage",
					fieldtype: "Select",
					label: __("Form"),
					options: "Syllabus\nResults",
					default: frm.doc.status.startsWith("Results") || frm.doc.status === "Approved" ? "Results" : "Syllabus",
					reqd: 1,
				},
				(v) =>
					frappe
						.call("ie_edu.tabee.faculty.get_links", { portfolio: frm.doc.name, stage: v.stage })
						.then((r) => ie_edu.tabee.show_faculty_links(r.message || [], v.stage, __("No working links for this form. Send new ones."))),
				__("Show Faculty Links"),
			), __("View"));
		if (manager) {
			frm.add_custom_button(__("Send Faculty Links"), () =>
				frappe.prompt(
					[
						{
							fieldname: "stage",
							fieldtype: "Select",
							label: __("Form"),
							options: "Syllabus\nResults",
							default: frm.doc.status.startsWith("Results") || frm.doc.status === "Approved" ? "Results" : "Syllabus",
							reqd: 1,
						},
						ie_edu.links.send_field(__("lecturers")),
						{ fieldname: "days", fieldtype: "Int", label: __("Valid for (days)"), default: 14, reqd: 1 },
					],
					(v) =>
						frappe
							.call("ie_edu.tabee.faculty.send_links", {
								portfolio: frm.doc.name,
								stage: v.stage,
								days: v.days,
								email: ie_edu.links.wants_email(v),
							})
							.then((r) =>
								ie_edu.tabee.show_faculty_links(r.message || [], v.stage),
							),
					__("One link per lecturer for this form. Their earlier link for it stops working."),
				),
			__("Action"));
		}
		if (manager && frm.doc.status === "Results Draft") {
			frm.call("is_capstone").then((r) => {
				if (!r.message) return;
				frm.add_custom_button(__("Compute Capstone CLO Scores"), () =>
					frm.call("compute_capstone_scores").then((res) => {
						frm.reload_doc();
						const m = res.message;
						frappe.msgprint(
							m.pending.length
								? __("Counts set for {0} CLOs. Still pending (not every round passed): {1}", [m.clos, m.pending.join(", ")])
								: __("Counts set for {0} CLOs. No student is pending.", [m.clos]),
						);
					}),
				__("Action"));
			});
		}
	},
});

frappe.provide("ie_edu.tabee");
ie_edu.tabee.show_faculty_links = (rows, stage, empty) =>
	ie_edu.links.show({
		title: __("{0} Faculty Links ({1})", [rows.length, stage]),
		columns: [
			{ key: "faculty", label: __("Code") },
			{ key: "faculty_name", label: __("Lecturer") },
			{ key: "coordinator", label: __("Coordinator") },
			{ key: "course", label: __("Course") },
			{ key: "stage", label: __("Form") },
			{ key: "expires", label: __("Expires") },
		],
		rows,
		empty,
	});
