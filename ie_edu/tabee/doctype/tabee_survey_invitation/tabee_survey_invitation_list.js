// Copyright (c) 2026, IE and contributors
// For license information, please see license.txt

frappe.listview_settings["TABEE Survey Invitation"] = {
	get_indicator(doc) {
		const colors = { "Not Sent": "gray", Sent: "orange", Responded: "green" };
		return [__(doc.status), colors[doc.status], `status,=,${doc.status}`];
	},
	onload(listview) {
		listview.page.add_actions_menu_item(__("Send Links"), () => {
			const names = listview.get_checked_items(true);
			if (!names.length) return frappe.msgprint(__("Select invitations first."));
			ie_edu.survey.send_links(names, () => listview.refresh());
		});
		listview.page.add_actions_menu_item(__("Show Links"), () => {
			const names = listview.get_checked_items(true);
			if (!names.length) return frappe.msgprint(__("Select invitations first."));
			ie_edu.survey.get_links(names);
		});
	},
};
