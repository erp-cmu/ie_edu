// State of the faculty form: the server's form, an editable draft, save and submit.
import {
	draftOf,
	getForm,
	gradeFor,
	saveForm,
	submitForm,
	type Draft,
	type FacultyForm,
} from "@/lib/faculty";
import { useQuery, useQueryClient } from "@tanstack/vue-query";
import { computed, onBeforeUnmount, ref, watch } from "vue";

const blank = (v: unknown) => v === null || v === undefined || v === "";

export function useFacultyForm(token: string) {
	const client = useQueryClient();
	const key = ["faculty", token];
	const query = useQuery({ queryKey: key, queryFn: () => getForm(token) });
	const data = computed(() => query.data.value);

	const draft = ref<Draft | null>(null);
	const snapshot = ref("");
	/** grids rebuild when this changes (after loading or saving), not while typing */
	const version = ref(0);
	const busy = ref(false);
	const error = ref<unknown>(null);
	const notice = ref("");
	/** Save was pressed: required fields still empty are outlined from now on */
	const checked = ref(false);

	function load(form: FacultyForm) {
		const d = draftOf(form);
		// a grade equal to what the floors give is not an override: it follows the total from now on
		for (const r of d.grades) {
			// withdrawn: shown as W in the total (a blank total is stored as 0)
			if (r.grade === "W" && !r.total) {
				r.total = "W";
				r.grade = null;
			}
			if (r.grade && r.grade === gradeFor(r.total, form.grade_floors, form.grading.earned)) r.grade = null;
		}
		draft.value = d;
		snapshot.value = JSON.stringify(d);
		version.value += 1;
	}
	watch(data, (f) => f && load(f), { immediate: true });

	const dirty = computed(() => !!draft.value && JSON.stringify(draft.value) !== snapshot.value);

	function payload(d: Draft): Draft {
		const keep = <T extends object>(rows: T[]) =>
			rows.filter((r) => Object.entries(r).some(([k, v]) => k !== "levels" && !blank(v)));
		return {
			...d,
			assessment_plan: keep(d.assessment_plan),
			schedule: keep(d.schedule),
			grades: d.grades.filter((r) => !blank(r.student) || !blank(r.total) || !blank(r.grade)),
			clo_levels: d.clo_levels.filter(
				(r) => !blank(r.student) || Object.values(r.levels ?? {}).some((v) => !blank(v)),
			),
		};
	}

	async function save(): Promise<boolean> {
		if (!draft.value) return false;
		checked.value = true;
		busy.value = true;
		error.value = null;
		notice.value = "";
		try {
			const form = await saveForm(token, payload(draft.value));
			client.setQueryData(key, form);
			notice.value = "saved";
			return true;
		} catch (e) {
			error.value = e;
			return false;
		} finally {
			busy.value = false;
		}
	}

	async function submit(): Promise<boolean> {
		if (dirty.value && !(await save())) return false;
		busy.value = true;
		error.value = null;
		try {
			const form = await submitForm(token);
			client.setQueryData(key, form);
			notice.value = "submitted";
			return true;
		} catch (e) {
			error.value = e;
			return false;
		} finally {
			busy.value = false;
		}
	}

	const warn = (e: BeforeUnloadEvent) => {
		if (dirty.value) e.preventDefault();
	};
	window.addEventListener("beforeunload", warn);
	onBeforeUnmount(() => window.removeEventListener("beforeunload", warn));

	return { query, data, draft, version, dirty, busy, error, notice, checked, save, submit };
}
