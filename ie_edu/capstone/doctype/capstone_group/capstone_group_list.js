// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.listview_settings["Capstone Group"] = {
	onload(listview) {
		listview.page.add_inner_button(__("Import Groups"), () => {
			const esc = frappe.utils.escape_html;
			const d = new frappe.ui.Dialog({
				title: __("Import Capstone Groups"),
				size: "extra-large",
				fields: [
					{ fieldname: "curriculum", fieldtype: "Link", options: "Curriculum", label: __("Curriculum"), reqd: 1 },
					{ fieldname: "academic_year", fieldtype: "Link", options: "Academic Year", label: __("Academic Year"), reqd: 1 },
					{ fieldname: "semester", fieldtype: "Select", options: "1\n2\n3", label: __("Semester"), reqd: 1, default: "1" },
					{ fieldname: "cb", fieldtype: "Column Break" },
					{
						fieldname: "text",
						fieldtype: "Code",
						label: __("Paste from Excel"),
						reqd: 1,
						description: __("One row per student: Student ID, Section, Project title, Advisor code, Co-advisor code. Rows with the same project title form one group."),
					},
					{ fieldname: "sb", fieldtype: "Section Break" },
					{ fieldname: "preview", fieldtype: "HTML" },
				],
				primary_action_label: __("Preview"),
				primary_action(v) {
					frappe.call("ie_edu.capstone.group_import.preview", v).then((r) => {
						const m = r.message;
						const list = (items, cls) =>
							items.length ? `<ul class="${cls}">${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
						const rows = m.groups
							.map(
								(g) => `<tr><td>${esc(g.sections_label)}</td><td>${esc(g.project_title)}</td><td>${esc(g.advisor || "")}${g.co_advisor ? " / " + esc(g.co_advisor) : ""}</td>
								<td>${g.members.map((x) => `${esc(x.student)} ${esc(x.student_name || "")}`).join("<br>")}</td>
								<td>${g.existing ? __("Update {0}", [esc(g.existing)]) : __("New")}</td></tr>`,
							)
							.join("");
						d.fields_dict.preview.$wrapper.html(
							list(m.errors, "text-danger") +
								list(m.warnings, "text-warning") +
								`<table class="table table-sm"><thead><tr><th>${__("Sections")}</th><th>${__("Project")}</th><th>${__("Advisor")}</th><th>${__("Members")}</th><th></th></tr></thead><tbody>${rows}</tbody></table>`,
						);
						if (!m.errors.length && m.groups.length) {
							d.set_primary_action(__("Import {0} Groups", [m.groups.length]), (v2) =>
								frappe.call("ie_edu.capstone.group_import.apply", v2).then((res) => {
									d.hide();
									frappe.msgprint(__("{0} groups created, {1} updated.", [res.message.created, res.message.updated]));
									listview.refresh();
								}),
							);
						}
					});
				},
			});
			d.show();
		});
	},
};
