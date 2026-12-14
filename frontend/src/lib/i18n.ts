// Two languages, Thai first. Pages write both texts inline: t("ส่ง", "Submit").
import { ref, watchEffect } from "vue";

export type Lang = "th" | "en";

export const lang = ref<Lang>((localStorage.getItem("ie_edu_lang") as Lang) || "th");

watchEffect(() => {
	localStorage.setItem("ie_edu_lang", lang.value);
	document.documentElement.lang = lang.value;
});

export function t(th: string, en: string): string {
	return lang.value === "th" ? th : en;
}

/** Pick the Thai or English value of a record field pair, falling back to the other. */
export function pick(th?: string | null, en?: string | null): string {
	return (lang.value === "th" ? th || en : en || th) ?? "";
}
