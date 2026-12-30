// What the page bar shows. A page that sets it (the faculty forms) replaces the department name, which
// then moves to the footer; other pages leave it empty.
import { ref } from "vue";

export interface PageHeader {
	title: string;
	/** badge on the right, such as the form's status */
	status?: string;
}
export const pageHeader = ref<PageHeader | null>(null);
