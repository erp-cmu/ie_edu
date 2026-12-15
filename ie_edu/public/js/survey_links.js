// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

// Create links (survey invitations, capstone evaluators) and show them once, to copy or download.
// Staff usually pass the links on themselves (LINE), so emailing is opt-in.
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

// A CSV that Excel opens correctly: UTF-8 with a byte order mark (BOM), so Thai is readable.
ie_edu.links.download_csv = (data, filename) => {
	const cell = (v) => {
		const t = String(v ?? "");
		return /[",\r\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
	};
	const text = data.map((row) => row.map(cell).join(",")).join("\r\n");
	const blob = new Blob(["\ufeff" + text], { type: "text/csv;charset=utf-8" });
	const a = document.createElement("a");
	a.href = URL.createObjectURL(blob);
	a.download = `${filename}.csv`;
	document.body.appendChild(a);
	a.click();
	a.remove();
	setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};

// rows: objects with `link`, `email`, `emailed`, `message`; columns: [{ key, label }] shown before the link.
// The CSV holds the columns, email, emailed, link and a ready-made message (last, for convenience).
ie_edu.links.show = ({ title, filename, columns, rows, empty }) => {
	if (!rows.length) {
		frappe.msgprint(empty || __("No links created."));
		return;
	}
	const esc = frappe.utils.escape_html;
	const head = columns.map((c) => `<th>${esc(c.label)}</th>`).join("");
	const body = rows
		.map(
			(r, i) => `<tr>${columns.map((c) => `<td>${esc(String(r[c.key] ?? ""))}</td>`).join("")}
			<td>${r.emailed ? `<span class="indicator-pill green">${__("Emailed")}</span>` : ""}</td>
			<td style="white-space:nowrap"><button class="btn btn-xs btn-default" data-copy="${i}">${__("Copy link")}</button></td>
			<td class="text-muted small" style="word-break:break-all">${esc(r.link)}</td></tr>`,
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
					"Links are shown only once. Download the CSV now; it also has a ready-made message per person.",
				)}</p>`,
			},
			{
				fieldname: "t",
				fieldtype: "HTML",
				options: `<div style="overflow-x:auto"><table class="table table-sm"><thead><tr>${head}<th></th><th></th><th>${__("Link")}</th></tr></thead><tbody>${body}</tbody></table></div>`,
			},
		],
		primary_action_label: __("Download CSV"),
		primary_action() {
			const data = [
				[...columns.map((c) => c.label), "Email", "Emailed", "Link", "Message"],
				...rows.map((r) => [
					...columns.map((c) => r[c.key] ?? ""),
					r.email || "",
					r.emailed ? "Yes" : "No",
					r.link,
					r.message || "",
				]),
			];
			ie_edu.links.download_csv(data, filename);
		},
	});
	d.$wrapper.on("click", "[data-copy]", (e) => {
		frappe.utils.copy_to_clipboard(rows[e.currentTarget.dataset.copy].link);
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

ie_edu.survey.show_links = (rows) =>
	ie_edu.links.show({
		title: __("{0} Survey Links", [rows.length]),
		filename: "survey_links",
		columns: [
			{ key: "student", label: __("Student") },
			{ key: "student_name", label: __("Name") },
			{ key: "survey", label: __("Survey") },
			{ key: "expires", label: __("Expires") },
		],
		rows,
		empty: __("No links created: every selected student has already responded."),
	});
