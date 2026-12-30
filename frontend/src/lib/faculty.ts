// Faculty form: one course portfolio opened by a lecturer's link, for the syllabus or the results stage.
// The server checks everything again; the rules here only give immediate feedback while typing.
import { call } from "./api";

export type Stage = "Syllabus" | "Results";

export interface Clo {
	clo_number: number;
	pi: string | null;
	pi_label: string | null;
	po: string | null;
	pi_th: string | null;
	pi_en: string | null;
	clo_th: string | null;
	clo_en: string | null;
	/** added on this page, not saved yet */
	new?: boolean;
}
export interface PlanRow {
	assessment_tool: string | null;
	percentage: number | null;
	clo_numbers: string | null;
	note: string | null;
}
export interface ScheduleRow {
	week: string | null;
	topic: string | null;
	lecture_hours: number | null;
	lab_hours: number | null;
	note: string | null;
}
export interface Floor {
	grade: string;
	min_total: number | null;
}
/** Course Evaluation (CMU) tab: one student's total and grade. */
export interface GradeRow {
	student: string | null;
	student_name?: string | null;
	section: string | null;
	/** "W" (withdrawn) may be typed here on the page; it is saved as no total and grade W */
	total: number | "W" | null;
	grade: string | null;
	non_ie?: boolean;
	other_curriculum?: boolean;
}
/** CLO Evaluation tab: one student's level 0-4 per CLO (keyed by CLO number). */
export interface LevelRow {
	student: string | null;
	student_name?: string | null;
	section: string | null;
	non_ie?: boolean;
	other_curriculum?: boolean;
	levels: Record<string, number | string>;
}
export type RubricRow = { clo_number: number } & Record<string, string | number | null>;
export interface CloResult {
	clo_number: number;
	assessment_tool: string | null;
	assessment_item: string | null;
	level_note: string | null;
	discussion: string | null;
	/** levels 0-4; typed when the CLO has no pasted levels */
	counts: number[];
	/** counted from the pasted levels (as of the last save) */
	pasted?: boolean;
	total?: number;
	average?: number | null;
	percent_pass?: number | null;
	passed?: boolean;
}
export interface Distribution {
	grades: string[];
	sections: { section: string; counts: Record<string, number>; total: number; average: number | null }[];
	overall: { section: string; counts: Record<string, number>; total: number; average: number | null };
}

export interface FacultyForm {
	portfolio: string;
	stage: Stage;
	status: string;
	editable: boolean;
	faculty: { id: string; name: string };
	is_coordinator: boolean;
	course: Record<string, any>;
	curriculum: { name: string; curriculum_name_th: string | null; curriculum_name_en: string | null };
	academic_year: string;
	semester: string;
	lecturers: { faculty: string; name: string; coordinator: boolean }[];
	clos: Clo[];
	assessment_plan: PlanRow[];
	tools: string[];
	/** the curriculum's program outcomes, for the CLO-PO mapping (Part 4) */
	pos: {
		name: string;
		label: string;
		short_th: string | null;
		description_th: string | null;
		description_en: string | null;
	}[];
	venues: string | null;
	references_main: string | null;
	references_recommended: string | null;
	grading_policy: string | null;
	schedule: ScheduleRow[];
	grading: { earned: string[]; floors: string[]; allowed: string[] };
	grade_floors: Floor[];
	grades: GradeRow[];
	clo_levels: LevelRow[];
	rubric: RubricRow[];
	clo_results: CloResult[];
	/** the capstone course: CLO counts come from capstone scoring, not from the paste */
	capstone: boolean;
	course_discussion: string | null;
	pass_level: number;
	pass_rate: number;
	distribution: Distribution | null;
	stats: {
		count: number | null;
		mean: number | null;
		sd: number | null;
		min: number | null;
		max: number | null;
	};
	/** what stops the submit */
	problems: string[];
	/** gaps that do not stop the submit */
	warnings: string[];
}

/** What the page edits and sends back on save. */
export type Draft = Pick<
	FacultyForm,
	| "clos"
	| "assessment_plan"
	| "venues"
	| "references_main"
	| "references_recommended"
	| "grading_policy"
	| "schedule"
	| "grade_floors"
	| "grades"
	| "clo_levels"
	| "rubric"
	| "clo_results"
	| "course_discussion"
>;

const M = "ie_edu.tabee.faculty";
export const getForm = (token: string) => call<FacultyForm>(`${M}.get_form`, { token });
export const saveForm = (token: string, data: Draft) =>
	call<FacultyForm>(`${M}.save_form`, { token, data }, { post: true });
export const submitForm = (token: string) => call<FacultyForm>(`${M}.submit_form`, { token }, { post: true });

export const NOT_GRADED = ["W", "I", "V"];
export const LEVELS = [0, 1, 2, 3, 4];
export const RUBRIC_FIELDS = LEVELS.flatMap((i) => [`level_${i}_th`, `level_${i}_en`]);

export function draftOf(f: FacultyForm): Draft {
	// a JSON copy: the form from the query is a reactive proxy, which structuredClone refuses
	const copy: FacultyForm = JSON.parse(JSON.stringify(f));
	// every CLO has a rubric row and a result row to edit
	const rubric = f.clos.map(
		(c) =>
			copy.rubric.find((r) => r.clo_number === c.clo_number) ??
			({ clo_number: c.clo_number, ...Object.fromEntries(RUBRIC_FIELDS.map((k) => [k, null])) } as RubricRow),
	);
	const clo_results = f.clos.map(
		(c) =>
			copy.clo_results.find((r) => r.clo_number === c.clo_number) ?? {
				clo_number: c.clo_number,
				assessment_tool: null,
				assessment_item: null,
				level_note: null,
				discussion: null,
				counts: [0, 0, 0, 0, 0],
			},
	);
	const floors = f.grading.floors.map(
		(g) => copy.grade_floors.find((x) => x.grade === g) ?? { grade: g, min_total: null },
	);
	return {
		clos: copy.clos,
		assessment_plan: copy.assessment_plan,
		venues: copy.venues,
		references_main: copy.references_main,
		references_recommended: copy.references_recommended,
		grading_policy: copy.grading_policy,
		schedule: copy.schedule,
		grade_floors: floors,
		grades: copy.grades,
		clo_levels: copy.clo_levels,
		rubric,
		clo_results,
		course_discussion: copy.course_discussion,
	};
}

/** The grade a total earns from the floors (best grade reached, else the lowest grade). */
export function gradeFor(total: GradeRow["total"], floors: Floor[], earned: string[]): string | null {
	if (typeof total !== "number" || Number.isNaN(total)) return null;
	const set = floors.filter((f) => f.min_total !== null && f.min_total !== undefined);
	if (!set.length) return null;
	for (const g of earned.slice(0, -1)) {
		const f = set.find((x) => x.grade === g);
		if (f && total >= (f.min_total as number)) return g;
	}
	return earned[earned.length - 1];
}

export const toNumber = (v: unknown): number | null => {
	if (v === null || v === undefined || v === "") return null;
	const n = Number(v);
	return Number.isFinite(n) ? n : null;
};

/** Counts, n, average, % at the pass level and pass/fail for counts at levels 0-4. */
export function summarize(counts: number[], passLevel: number, passRate: number) {
	const total = counts.reduce((a, b) => a + b, 0);
	const average = total ? counts.reduce((a, n, i) => a + i * n, 0) / total : 0;
	const percent = total ? (100 * counts.slice(passLevel).reduce((a, b) => a + b, 0)) / total : 0;
	return { counts, total, average, percent, passed: total > 0 && percent >= passRate };
}

export const isBlank = (v: unknown) => v === null || v === undefined || String(v).trim() === "";

/** What one CLO still needs before the results can be submitted. */
export interface CloMissing {
	/** rubric levels with no text in either language */
	rubric: number[];
	/** no result: no pasted levels that count and no typed counts */
	counts: boolean;
	tool: boolean;
	item: boolean;
	/** below the pass rate with no discussion */
	discussion: boolean;
}

/** Required results fields still empty, by CLO number; the tab badges and the red borders both use it.
 * Mirrors the per-CLO checks of `results_blocking` on the server. */
export function missingFields(
	draft: Draft,
	summaries: Record<number, { total: number; passed: boolean }>,
): Record<number, CloMissing> {
	return Object.fromEntries(
		draft.clo_results.map((r) => {
			const n = r.clo_number;
			const rubric = draft.rubric.find((x) => x.clo_number === n);
			const { total, passed } = summaries[n];
			return [
				n,
				{
					rubric: LEVELS.filter(
						(i) => isBlank(rubric?.[`level_${i}_th`]) && isBlank(rubric?.[`level_${i}_en`]),
					),
					counts: !total,
					tool: isBlank(r.assessment_tool),
					item: isBlank(r.assessment_item),
					discussion: total > 0 && !passed && isBlank(r.discussion),
				},
			];
		}),
	);
}

/** What the syllabus still needs before it can be submitted; mirrors `syllabus_problems` on the server,
 * except what only the staff can fix (coordinator, PI assignment). */
export function syllabusMissing(draft: Draft) {
	const planned = new Set(
		draft.assessment_plan.flatMap((r) => String(r.clo_numbers ?? "").match(/\d+/g) ?? []).map(Number),
	);
	const percent = draft.assessment_plan.reduce((a, r) => a + (Number(r.percentage) || 0), 0);
	return {
		noClos: !draft.clos.length,
		/** CLOs with no wording in either language */
		wording: draft.clos.filter((c) => isBlank(c.clo_th) && isBlank(c.clo_en)).map((c) => c.clo_number),
		/** CLOs no row of the assessment plan measures */
		unplanned: draft.clos.filter((c) => !planned.has(c.clo_number)).map((c) => c.clo_number),
		/** the plan does not add up to 100% */
		percent: Math.abs(percent - 100) > 0.0001,
	};
}

/** Per CLO, the counts of pasted levels among IE students of the curriculum that the grades do not mark
 * W, I or V (`skip`); `others` are the IDs known to be non-IE or from another curriculum. */
export function pastedCounts(rows: LevelRow[], clo: number, skip: Set<string>, others: Set<string>) {
	const counts = [0, 0, 0, 0, 0];
	for (const r of rows) {
		const id = r.student ?? "";
		if (!id || skip.has(id) || others.has(id)) continue;
		const v = toNumber(r.levels?.[String(clo)]);
		if (v !== null && LEVELS.includes(v)) counts[v] += 1;
	}
	return counts;
}
