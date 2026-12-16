// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

// Create and show links (faculty forms, capstone evaluators, survey invitations) to copy. Staff usually
// pass the links on themselves (LINE), so emailing is opt-in.
frappe.provide("ie_edu.survey");
frappe.provide("ie_edu.links");

const SHOW = __("Show links to copy");
const EMAIL = __("Email and show links");

// The "How to send" field shared by the dialogs that create links.
ie_edu.links.send_field = (who) => ({
	fieldname: "send",
	fieldtype: "Select",
	label: __("How to send"),
	options: [SHOW, EMAIL].join("\n"),
	default: SHOW,
	reqd: 1,
	description: __("Email goes only to {0} who have an email address.", [who]),
});
ie_edu.links.wants_email = (v) => (v.send === EMAIL ? 1 : 0);

// rows: objects with `link`, `emailed`, `message`; columns: [{ key, label }] shown before the link.
// `link` is empty for a link made before links were stored encrypted: it cannot be shown, send a new one.
// The links stay in the system: anyone who can open the record can show them again (each view is logged),
// so there is no file to save or pass on.
ie_edu.links.show = ({ title, columns, rows, empty }) => {
	if (!rows.length) {
		frappe.msgprint(empty || __("No links."));
		return;
	}
	const esc = frappe.utils.escape_html;
	const head = columns.map((c) => `<th>${esc(c.label)}</th>`).join("");
	const body = rows
		.map(
			(r, i) => `<tr>${columns.map((c) => `<td>${esc(String(r[c.key] ?? ""))}</td>`).join("")}
			<td>${r.emailed ? `<span class="indicator-pill green">${__("Emailed")}</span>` : ""}</td>
			<td style="white-space:nowrap">${
				r.link
					? `<button class="btn btn-xs btn-default" data-copy="link" data-i="${i}">${__("Copy link")}</button>
					   <button class="btn btn-xs btn-default" data-copy="message" data-i="${i}">${__("Copy message")}</button>`
					: ""
			}</td>
			<td class="text-muted small" style="word-break:break-all">${
				r.link ? esc(r.link) : esc(__("Made before links were kept; send a new link to show it."))
			}</td></tr>`,
		)
		.join("");
	const d = new frappe.ui.Dialog({
		title,
		size: "extra-large",
		fields: [
			{
				fieldname: "note",
				fieldtype: "HTML",
				options: `<p class="text-muted small">${__(
					"Anyone who can open this record can show these links again, so there is no need to save or forward them. Each time links are shown, it is logged. Copy message gives a ready-made Thai message with the link.",
				)}</p>`,
			},
			{
				fieldname: "t",
				fieldtype: "HTML",
				options: `<div style="overflow-x:auto"><table class="table table-sm"><thead><tr>${head}<th></th><th></th><th>${__("Link")}</th></tr></thead><tbody>${body}</tbody></table></div>`,
			},
		],
	});
	d.$wrapper.on("click", "[data-copy]", (e) => {
		const { copy, i } = e.currentTarget.dataset;
		frappe.utils.copy_to_clipboard(rows[i][copy]);
	});
	d.show();
};

ie_edu.survey.send_links = (invitations, after) => {
	const d = new frappe.ui.Dialog({
		title: __("Send Survey Links"),
		fields: [
			ie_edu.links.send_field(__("students")),
			{ fieldname: "days", fieldtype: "Int", label: __("Valid for (days)"), default: 14, reqd: 1 },
			{
				fieldname: "info",
				fieldtype: "HTML",
				options: `<p class="text-muted small">${__("Earlier links of these invitations stop working.")}</p>`,
			},
		],
		primary_action_label: __("Create Links"),
		primary_action(v) {
			frappe
				.call("ie_edu.tabee.survey.send_links", { invitations, days: v.days, email: ie_edu.links.wants_email(v) })
				.then((r) => {
					d.hide();
					ie_edu.survey.show_links(r.message || []);
					after && after();
				});
		},
	});
	d.show();
};

ie_edu.survey.show_links = (rows, empty) =>
	ie_edu.links.show({
		title: __("{0} Survey Links", [rows.length]),
		columns: [
			{ key: "student", label: __("Student") },
			{ key: "student_name", label: __("Name") },
			{ key: "survey", label: __("Survey") },
			{ key: "expires", label: __("Expires") },
		],
		rows,
		empty: empty || __("No links created: every selected student has already responded."),
	});

// Show the working links of these invitations again (anyone who can open them).
ie_edu.survey.get_links = (invitations) =>
	frappe
		.call("ie_edu.tabee.survey.get_links", { invitations })
		.then((r) =>
			ie_edu.survey.show_links(
				r.message || [],
				__("No working links: these invitations were answered, never sent, or their links expired."),
			),
		);
