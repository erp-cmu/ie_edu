// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

// Send one-time survey links for invitations and show them once, for on-site sessions.
frappe.provide("ie_edu.survey");

ie_edu.survey.send_links = (invitations, after) => {
	const d = new frappe.ui.Dialog({
		title: __("Send Survey Links"),
		fields: [
			{ fieldname: "days", fieldtype: "Int", label: __("Valid for (days)"), default: 14, reqd: 1 },
			{ fieldname: "email", fieldtype: "Check", label: __("Email students who have an email address"), default: 1 },
			{ fieldname: "info", fieldtype: "HTML", options: `<p class="text-muted small">${__(
				"Earlier links of these invitations stop working. Links are shown once: download them now if you hand them out on site.",
			)}</p>` },
		],
		primary_action_label: __("Create Links"),
		primary_action(v) {
			frappe.call("ie_edu.tabee.survey.send_links", { invitations, days: v.days, email: v.email }).then((r) => {
				d.hide();
				ie_edu.survey.show_links(r.message || []);
				after && after();
			});
		},
	});
	d.show();
};

ie_edu.survey.show_links = (rows) => {
	if (!rows.length) {
		frappe.msgprint(__("No links created: every selected student has already responded."));
		return;
	}
	const esc = frappe.utils.escape_html;
	const body = rows
		.map((r) => `<tr><td>${esc(r.student)}</td><td>${esc(r.student_name || "")}</td><td>${r.emailed ? __("Emailed") : ""}</td><td><a href="${esc(r.link)}" target="_blank">${esc(r.link)}</a></td></tr>`)
		.join("");
	const d = new frappe.ui.Dialog({
		title: __("{0} Survey Links", [rows.length]),
		size: "extra-large",
		fields: [{ fieldname: "t", fieldtype: "HTML", options: `<table class="table table-sm"><thead><tr><th>${__("Student")}</th><th>${__("Name")}</th><th></th><th>${__("Link")}</th></tr></thead><tbody>${body}</tbody></table>` }],
		primary_action_label: __("Download CSV"),
		primary_action() {
			const data = [["Student", "Name", "Email", "Emailed", "Link"], ...rows.map((r) => [r.student, r.student_name, r.email || "", r.emailed ? "Yes" : "No", r.link])];
			frappe.tools.downloadify(data, null, "survey_links");
		},
	});
	d.show();
};
