<script setup lang="ts">
// Results stage, in the order of the university form TABEE_2: rubrics, CLO evaluation, the course
// evaluation (grades) and the discussion. CLO levels and grades are pasted separately (different people
// may keep them), matched by student ID. A CLO with pasted levels gets its counts from them; a CLO
// without takes typed counts. Names, grades from the floors, the distribution and the statistics come
// back from the server on save.
import DataGrid, { type GridMark, type GridRow } from "@/components/DataGrid.vue";
import {
	LEVELS,
	NOT_GRADED,
	isBlank as blank,
	missingFields,
	pastedCounts,
	summarize,
	toNumber,
	type Draft,
	type FacultyForm,
	type GradeRow,
	type LevelRow,
} from "@/lib/faculty";
import { pick, t } from "@/lib/i18n";
import TodoList from "@/pages/faculty/TodoList.vue";
import { computed, ref } from "vue";

const props = defineProps<{ form: FacultyForm; draft: Draft; version: number; checked: boolean }>();
const ro = computed(() => !props.form.editable);
const clos = computed(() => props.form.clos);

type Tab = "rubric" | "clo" | "grade" | "discussion";
const tab = ref<"overview" | Tab>("overview");

const ID = /^\d{9}$/;
/** after Save is pressed, required fields that are still empty get a red border */
const outline = computed(() => props.checked && !ro.value);

// what the server knows about each student after the last save
const savedLevels = computed(() => new Map(props.form.clo_levels.map((r) => [r.student ?? "", r])));
const savedGrades = computed(() => new Map(props.form.grades.map((r) => [r.student ?? "", r])));
const nameOf = (s?: { student_name?: string | null; non_ie?: boolean } | null) =>
	s ? (s.non_ie ? t("นอกภาควิชา", "Non-IE") : (s.student_name ?? null)) : null;
const others = computed(
	() =>
		new Set(
			[...props.form.clo_levels, ...props.form.grades]
				.filter((r) => r.non_ie || r.other_curriculum)
				.map((r) => r.student ?? ""),
		),
);
const notGraded = computed(
	() =>
		new Set(
			props.draft.grades
				.filter((r) => r.total === "W" || NOT_GRADED.includes((r.grade ?? "").toUpperCase()))
				.map((r) => r.student ?? ""),
		),
);

function idMarks(
	rows: { student: string | null }[],
	m: Map<string, GridMark>,
	filled: (i: number) => boolean,
) {
	const seen = new Set<string>();
	rows.forEach((r, y) => {
		const id = r.student ?? "";
		if (!id && filled(y)) m.set(`${y}:student`, { kind: "error", message: t("ไม่มีรหัส", "No student ID") });
		if (!id) return;
		if (!ID.test(id))
			m.set(`${y}:student`, {
				kind: "error",
				message: t("รหัสต้องเป็นตัวเลข 9 หลัก", "The ID must be 9 digits"),
			});
		else if (seen.has(id)) m.set(`${y}:student`, { kind: "error", message: t("รหัสซ้ำ", "Duplicate ID") });
		seen.add(id);
		if (others.value.has(id))
			m.set(`${y}:student_name`, {
				kind: "info",
				message: t(
					"นอกภาควิชาหรือหลักสูตรอื่น: ไม่นับใน CLO",
					"Non-IE or another curriculum: not counted in CLOs",
				),
			});
	});
}
const cleanId = (v: unknown) => (blank(v) ? null : String(v).replace(/\s+/g, ""));

// --- CLO levels grid ---------------------------------------------------------------------------------
const levelColumns = computed(() => [
	{ key: "student", title: t("รหัสนักศึกษา", "Student ID"), width: 120, align: "center" as const },
	{ key: "student_name", title: t("ชื่อ", "Name"), width: 200, readOnly: true },
	{ key: "section", title: t("ตอน", "Section"), width: 80, align: "center" as const },
	...clos.value.map((c) => ({
		key: `clo_${c.clo_number}`,
		title: `CLO${c.clo_number}`,
		type: "number" as const,
		width: 80,
	})),
]);
const levelRows = computed<GridRow[]>(() =>
	props.draft.clo_levels.map((r) => ({
		student: r.student,
		student_name: nameOf(savedLevels.value.get(r.student ?? "")),
		section: r.section,
		...Object.fromEntries(
			clos.value.map((c) => [`clo_${c.clo_number}`, r.levels?.[String(c.clo_number)] ?? null]),
		),
	})),
);
function setLevels(rows: GridRow[]) {
	props.draft.clo_levels = rows.map((row) => {
		const levels: Record<string, number | string> = {};
		for (const c of clos.value) {
			const v = row[`clo_${c.clo_number}`];
			if (!blank(v)) levels[String(c.clo_number)] = v as number | string;
		}
		return {
			student: cleanId(row.student),
			section: blank(row.section) ? null : String(row.section),
			levels,
		} as LevelRow;
	});
}
/** CLOs with at least one pasted level on the page now */
const pastedNow = computed(
	() =>
		new Set(
			clos.value
				.filter((c) => props.draft.clo_levels.some((r) => !blank(r.levels?.[String(c.clo_number)])))
				.map((c) => c.clo_number),
		),
);
const levelMarks = computed(() => {
	const m = new Map<string, GridMark>();
	idMarks(props.draft.clo_levels, m, (y) => Object.keys(props.draft.clo_levels[y].levels ?? {}).length > 0);
	props.draft.clo_levels.forEach((r, y) => {
		const id = r.student ?? "";
		const counted = !!id && !others.value.has(id) && !notGraded.value.has(id);
		for (const c of clos.value) {
			const raw = r.levels?.[String(c.clo_number)];
			const key = `${y}:clo_${c.clo_number}`;
			if (blank(raw)) {
				if (counted && pastedNow.value.has(c.clo_number))
					m.set(key, {
						kind: "missing",
						message: t("ยังไม่มีระดับ (ขาดสอบ = 0)", "No level yet (a missed exam is 0)"),
					});
			} else if (!LEVELS.includes(toNumber(raw) as number)) {
				m.set(key, {
					kind: "error",
					message: t("ระดับต้องเป็น 0, 1, 2, 3 หรือ 4", "Level must be 0, 1, 2, 3 or 4"),
				});
			}
		}
	});
	return m;
});

// --- per-CLO results ------------------------------------------------------------------------------------
const resultOf = (n: number) => props.draft.clo_results.find((r) => r.clo_number === n)!;
const isPasted = (n: number) => !props.form.capstone && pastedNow.value.has(n);
const summaries = computed(() =>
	Object.fromEntries(
		clos.value.map((c) => {
			const n = c.clo_number;
			const counts = isPasted(n)
				? pastedCounts(props.draft.clo_levels, n, notGraded.value, others.value)
				: resultOf(n).counts.map((x) => Math.max(0, Math.floor(Number(x) || 0)));
			return [n, summarize(counts, props.form.pass_level, props.form.pass_rate)];
		}),
	),
);
/** required fields still empty, per CLO */
const missingOf = computed(() => missingFields(props.draft, summaries.value));
const plannedTools = (n: number) =>
	props.form.assessment_plan
		.filter((p) => (p.clo_numbers ?? "").split(/[^0-9]+/).includes(String(n)))
		.map((p) => p.assessment_tool)
		.filter(Boolean) as string[];
const toolOptions = (n: number) => [...new Set([...plannedTools(n), ...props.form.tools])];

// --- rubric ---------------------------------------------------------------------------------------------
const rubricColumns = computed(() => [
	{ key: "level", title: t("ระดับ", "Level"), width: 60, readOnly: true, align: "center" as const },
	{ key: "th", title: t("ภาษาไทย", "Thai"), width: 420 },
	{ key: "en", title: t("ภาษาอังกฤษ", "English"), width: 420 },
]);
const rubricOf = (n: number) => props.draft.rubric.find((r) => r.clo_number === n)!;
const rubricRows = (n: number): GridRow[] =>
	[...LEVELS]
		.reverse()
		.map((i) => ({ level: i, th: rubricOf(n)[`level_${i}_th`], en: rubricOf(n)[`level_${i}_en`] }));
function setRubric(n: number, rows: GridRow[]) {
	const r = rubricOf(n);
	rows.forEach((row) => {
		const i = Number(row.level);
		if (!LEVELS.includes(i)) return;
		r[`level_${i}_th`] = (row.th as string) ?? null;
		r[`level_${i}_en`] = (row.en as string) ?? null;
	});
}
const rubricComplete = (n: number) => !missingOf.value[n].rubric.length;
/** per CLO, both cells of each level with no text in either language (either one is enough) */
const rubricMarks = computed(() =>
	Object.fromEntries(
		clos.value.map((c) => {
			const m = new Map<string, GridMark>();
			if (outline.value)
				rubricRows(c.clo_number).forEach((row, y) => {
					if (!missingOf.value[c.clo_number].rubric.includes(Number(row.level))) return;
					const message = t("ต้องกรอกภาษาใดภาษาหนึ่ง", "Required in either language");
					for (const key of ["th", "en"]) m.set(`${y}:${key}`, { kind: "required", message });
				});
			return [c.clo_number, m];
		}),
	),
);

// --- grades ---------------------------------------------------------------------------------------------
const gradeColumns = computed(() => [
	{ key: "student", title: t("รหัสนักศึกษา", "Student ID"), width: 120, align: "center" as const },
	{ key: "student_name", title: t("ชื่อ", "Name"), width: 200, readOnly: true },
	{ key: "section", title: t("ตอน", "Section"), width: 80, align: "center" as const },
	{ key: "total", title: t("คะแนนรวม", "Total"), type: "number" as const, width: 90 },
	{
		key: "grade",
		title: t("เกรด (ถ้าไม่ตามเกณฑ์)", "Grade (if not from floors)"),
		type: "dropdown" as const,
		source: props.form.grading.allowed,
		width: 150,
	},
	{ key: "final", title: t("เกรด", "Grade"), width: 70, readOnly: true, align: "center" as const },
]);
const gradeRows = computed<GridRow[]>(() =>
	props.draft.grades.map((r) => {
		const s = savedGrades.value.get(r.student ?? "");
		return {
			student: r.student,
			student_name: nameOf(s),
			section: r.section,
			total: r.total,
			grade: r.grade,
			final: s?.grade ?? null,
		};
	}),
);
const isW = (v: unknown) => typeof v === "string" && v.trim().toUpperCase() === "W";
function setGrades(rows: GridRow[]) {
	props.draft.grades = rows.map(
		(row) =>
			({
				student: cleanId(row.student),
				section: blank(row.section) ? null : String(row.section),
				total: (isW(row.total) ? "W" : row.total) as GradeRow["total"],
				grade: blank(row.grade) ? null : String(row.grade).toUpperCase(),
			}) as GradeRow,
	);
}
const gradeMarks = computed(() => {
	const m = new Map<string, GridMark>();
	const allowed = props.form.grading.allowed;
	idMarks(
		props.draft.grades,
		m,
		(y) => !blank(props.draft.grades[y].total) || !blank(props.draft.grades[y].grade),
	);
	props.draft.grades.forEach((r, y) => {
		const total = r.total as unknown;
		if (total !== null && total !== "W" && (typeof total !== "number" || total < 0 || total > 100))
			m.set(`${y}:total`, {
				kind: "error",
				message: t("คะแนนรวม 0 ถึง 100 หรือ W", "Total must be 0 to 100, or W"),
			});
		const grade = (r.grade ?? "").toUpperCase();
		if (total === "W" && grade && grade !== "W")
			m.set(`${y}:total`, {
				kind: "error",
				message: t("คะแนนรวมเป็น W แต่เกรดไม่ใช่ W", "The total is W but the grade is not"),
			});
		if (grade && !allowed.includes(grade))
			m.set(`${y}:grade`, { kind: "error", message: allowed.join(", ") });
	});
	return m;
});
const errors = (m: Map<string, GridMark>) => [...m.values()].filter((x) => x.kind === "error").length;
const missing = (m: Map<string, GridMark>) => [...m.values()].filter((x) => x.kind === "missing").length;
const floorTitle = (g: string) => (g === "S" ? t("ผ่าน (S) ตั้งแต่", "S from") : `${g} ≥`);

// --- tab badges: red = stops the submit, amber = a warning -------------------------------------------
const below = (n: number) => summaries.value[n].total > 0 && !summaries.value[n].passed;
const badges = computed<Record<Tab, { red: number; amber: number }>>(() => ({
	rubric: { red: clos.value.filter((c) => !rubricComplete(c.clo_number)).length, amber: 0 },
	clo: {
		red:
			errors(levelMarks.value) +
			clos.value.filter((c) => {
				const m = missingOf.value[c.clo_number];
				return m.counts || m.tool || m.item;
			}).length,
		amber: missing(levelMarks.value),
	},
	grade: {
		red: errors(gradeMarks.value),
		amber:
			props.draft.grades.length && !props.draft.grade_floors.some((f) => f.min_total !== null) ? 1 : 0,
	},
	discussion: {
		red: clos.value.filter((c) => missingOf.value[c.clo_number].discussion).length,
		amber: 0,
	},
}));
const TABS: { key: Tab; th: string; en: string }[] = [
	{ key: "rubric", th: "เกณฑ์การประเมิน CLO", en: "Rubrics for CLO Evaluation" },
	{ key: "clo", th: "การประเมิน CLO", en: "CLO Evaluation" },
	{ key: "grade", th: "การประเมินผลกระบวนวิชา (มช.)", en: "Course Evaluation (CMU)" },
	{ key: "discussion", th: "บทอภิปรายเพื่อการปรับปรุงกระบวนวิชา", en: "Discussion for course improvement" },
];
const todo = computed(() => {
	const notes: Partial<Record<Tab, string | false>> = {
		grade: !props.draft.grades.length && t("ยังไม่มีข้อมูล", "No grades yet"),
		discussion:
			!clos.value.some((c) => summaries.value[c.clo_number].total) &&
			t("รอผลการประเมิน CLO", "After the CLO results"),
	};
	return TABS.map((x, i) => ({
		key: x.key,
		label: `${i + 1}. ${t(x.th, x.en)}`,
		...badges.value[x.key],
		note: notes[x.key],
	}));
});
const fmt = (v: number | null | undefined, digits = 2) =>
	v === null || v === undefined ? "-" : Number(v).toFixed(digits);
</script>

<template>
	<div class="space-y-4">
		<div role="tablist" class="tabs-box tabs flex-wrap bg-base-100 shadow-sm">
			<button
				role="tab"
				type="button"
				class="tab"
				:class="{ 'tab-active': tab === 'overview' }"
				@click="tab = 'overview'"
			>
				{{ t("ภาพรวม", "Overview") }}
			</button>
			<button
				v-for="(x, i) in TABS"
				:key="x.key"
				role="tab"
				type="button"
				class="tab gap-2"
				:class="{ 'tab-active': tab === x.key }"
				@click="tab = x.key"
			>
				{{ i + 1 }}. {{ t(x.th, x.en) }}
				<span v-if="!ro && badges[x.key].red" class="badge badge-sm badge-error">{{
					badges[x.key].red
				}}</span>
				<span v-else-if="!ro && badges[x.key].amber" class="badge badge-sm badge-warning">{{
					badges[x.key].amber
				}}</span>
			</button>
		</div>

		<!-- Overview: course details and what is left to do -->
		<template v-if="tab === 'overview'">
			<slot name="overview" />
			<TodoList v-if="!ro" :items="todo" :problems="form.problems" @go="(k) => (tab = k)" />
		</template>

		<!-- 1. Rubrics -->
		<template v-if="tab === 'rubric'">
			<section v-for="c in clos" :key="c.clo_number" class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title flex-wrap">
						CLO{{ c.clo_number }}
						<span v-if="c.pi_label" class="badge badge-secondary">{{ c.pi_label }}</span>
						<span v-else class="badge badge-ghost">{{ t("ไม่มี PI", "No PI") }}</span>
						<span v-if="!ro && !rubricComplete(c.clo_number)" class="badge badge-error">
							{{ t("ยังไม่ครบทุกระดับ", "Not every level filled") }}
						</span>
					</h2>
					<p class="text-sm text-base-content/70">{{ pick(c.clo_th, c.clo_en) }}</p>
					<p class="text-xs text-base-content/60">
						{{
							t(
								"กรอกทุกระดับ 0-4 ภาษาใดภาษาหนึ่งก็ได้",
								"Fill every level 0-4; either language is enough.",
							)
						}}
					</p>
					<DataGrid
						:columns="rubricColumns"
						:rows="rubricRows(c.clo_number)"
						:version="version"
						:read-only="ro"
						:spare="0"
						:marks="rubricMarks[c.clo_number]"
						@update:rows="(rows) => setRubric(c.clo_number, rows)"
					/>
				</div>
			</section>
		</template>

		<!-- 2. CLO evaluation -->
		<template v-if="tab === 'clo'">
			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">{{ t("ระดับ CLO ของนักศึกษา", "Student CLO levels") }}</h2>
					<p v-if="form.capstone" role="alert" class="alert alert-soft text-sm alert-info">
						{{
							t(
								"กระบวนวิชาโครงงาน: ระดับ CLO มาจากการประเมินโครงงาน",
								"Capstone course: CLO levels come from the capstone evaluations.",
							)
						}}
					</p>
					<template v-else>
						<p class="text-sm text-base-content/70">
							{{
								t(
									"วางจาก Excel ได้: รหัสนักศึกษา, ตอน, ระดับ 0-4 ของแต่ละ CLO ไม่ต้องเรียงตามไฟล์เกรด CLO ที่ไม่ได้วางระดับ ให้กรอกจำนวนนักศึกษาแต่ละระดับในกล่องด้านล่างแทน",
									"Paste from Excel: student ID, section, level 0-4 per CLO, in any order (matched to the grades by ID). For a CLO with no pasted levels, type the number of students at each level in its box below instead.",
								)
							}}
						</p>
						<DataGrid
							:columns="levelColumns"
							:rows="levelRows"
							:version="version"
							:read-only="ro"
							:spare="10"
							:marks="levelMarks"
							:max-height="560"
							@update:rows="setLevels"
						/>
						<p v-if="errors(levelMarks)" class="text-sm text-error">
							{{
								t(
									`มี ${errors(levelMarks)} ช่องที่ไม่ถูกต้อง (สีแดง)`,
									`${errors(levelMarks)} cells are wrong (red)`,
								)
							}}
						</p>
						<p class="text-xs text-base-content/60">
							{{
								t(
									`นับเฉพาะนักศึกษาหลักสูตร ${form.curriculum.name} ที่ไม่ได้ W, I, V ในไฟล์เกรด`,
									`Only students of ${form.curriculum.name} who are not W, I or V in the grades are counted.`,
								)
							}}
						</p>
					</template>
				</div>
			</section>

			<section v-for="c in clos" :key="c.clo_number" class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title flex-wrap">
						CLO{{ c.clo_number }}
						<span v-if="c.pi_label" class="badge badge-secondary">{{ c.pi_label }}</span>
						<span
							v-if="summaries[c.clo_number].total && summaries[c.clo_number].passed"
							class="badge badge-success"
						>
							{{ t("ผ่านเกณฑ์", "Passed") }}
						</span>
						<span v-else-if="summaries[c.clo_number].total" class="badge badge-warning">
							{{ t("ต่ำกว่าเกณฑ์: อภิปรายในแท็บ 4", "Below: discuss in tab 4") }}
						</span>
					</h2>
					<p class="text-sm text-base-content/70">{{ pick(c.clo_th, c.clo_en) }}</p>
					<div class="overflow-x-auto">
						<table class="table w-auto text-[15px]">
							<thead>
								<tr>
									<th v-for="i in LEVELS" :key="i" class="text-center">
										{{ t("ระดับ", "Level") }} {{ i }}
									</th>
									<th class="text-center">n</th>
									<th class="text-center">{{ t("เฉลี่ย", "Average") }}</th>
									<th class="text-center">
										{{ t(`ร้อยละ ≥ ${form.pass_level}`, `% at ${form.pass_level}+`) }}
									</th>
								</tr>
							</thead>
							<tbody>
								<tr>
									<td v-for="i in LEVELS" :key="i" class="text-center">
										<input
											v-if="!form.capstone && !isPasted(c.clo_number) && !ro"
											v-model.number="resultOf(c.clo_number).counts[i]"
											type="number"
											min="0"
											step="1"
											class="input w-20 text-center input-sm"
											:class="{
												'input-error': outline && missingOf[c.clo_number].counts,
											}"
										/>
										<span v-else>{{ summaries[c.clo_number].counts[i] }}</span>
									</td>
									<td class="text-center">{{ summaries[c.clo_number].total }}</td>
									<td class="text-center">{{ fmt(summaries[c.clo_number].average) }}</td>
									<td class="text-center">{{ fmt(summaries[c.clo_number].percent) }}</td>
								</tr>
							</tbody>
						</table>
					</div>
					<p class="text-xs text-base-content/60">
						{{
							form.capstone
								? t("จากการประเมินโครงงาน", "From the capstone evaluations.")
								: isPasted(c.clo_number)
									? t("นับจากระดับที่วางด้านบน", "Counted from the pasted levels above.")
									: t(
											"กรอกจำนวนนักศึกษาแต่ละระดับ หรือวางระดับรายคนด้านบน",
											"Type the number of students at each level, or paste levels above.",
										)
						}}
					</p>
					<div class="mt-2 grid gap-3 md:grid-cols-2">
						<label>
							<span class="text-sm font-medium">{{
								t("เครื่องมือการประเมิน", "Assessment tool")
							}}</span>
							<select
								v-model="resultOf(c.clo_number).assessment_tool"
								:disabled="ro || form.capstone"
								class="select mt-1 w-full"
								:class="{
									'select-error': outline && !form.capstone && missingOf[c.clo_number].tool,
								}"
							>
								<option :value="null">-</option>
								<option v-for="tool in toolOptions(c.clo_number)" :key="tool" :value="tool">
									{{ tool
									}}{{
										plannedTools(c.clo_number).includes(tool)
											? ""
											: ` (${t("ไม่อยู่ในแผน", "not in the plan")})`
									}}
								</option>
							</select>
						</label>
						<label>
							<span class="text-sm font-medium">{{
								t("ข้อ / งานที่มอบหมาย", "Question / assignment no.")
							}}</span>
							<input
								v-model="resultOf(c.clo_number).assessment_item"
								:disabled="ro || form.capstone"
								class="input mt-1 w-full"
								:class="{
									'input-error': outline && !form.capstone && missingOf[c.clo_number].item,
								}"
							/>
						</label>
						<label class="md:col-span-2">
							<span class="text-sm font-medium">{{ t("หมายเหตุ", "Note") }}</span>
							<span class="text-xs text-base-content/60"> ({{ t("ไม่บังคับ", "optional") }})</span>
							<textarea
								v-model="resultOf(c.clo_number).level_note"
								:disabled="ro"
								rows="2"
								class="textarea mt-1 w-full"
							/>
						</label>
					</div>
				</div>
			</section>
		</template>

		<!-- 3. Course evaluation (CMU) -->
		<template v-if="tab === 'grade'">
			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">{{ t("ผลการเรียนของนักศึกษา", "Student grades") }}</h2>
					<p class="text-sm text-base-content/70">
						{{
							t(
								"วางจาก Excel ได้: รหัสนักศึกษา, ตอน, คะแนนรวม (0-100 หรือ W ถ้าถอน), เกรด ถ้าไม่ใส่เกรด ระบบคำนวณจากเกณฑ์ด้านล่าง ชื่อและเกรดจะแสดงเมื่อกดบันทึก",
								"Paste from Excel: student ID, section, total (0-100, or W if withdrawn), grade. A blank grade is worked out from the floors below. Names and grades appear when you save.",
							)
						}}
					</p>
					<div class="flex flex-wrap items-end gap-3">
						<label v-for="f in draft.grade_floors" :key="f.grade" class="w-24">
							<span class="text-xs font-medium">{{ floorTitle(f.grade) }}</span>
							<input
								v-model.number="f.min_total"
								:disabled="ro"
								type="number"
								min="0"
								max="100"
								step="0.01"
								class="input mt-1 w-full input-sm"
							/>
						</label>
						<span class="pb-1 text-xs text-base-content/60">{{
							t("คะแนนรวมขั้นต่ำของแต่ละเกรด", "Lowest total for each grade")
						}}</span>
					</div>
					<DataGrid
						:columns="gradeColumns"
						:rows="gradeRows"
						:version="version"
						:read-only="ro"
						:spare="10"
						:marks="gradeMarks"
						:max-height="560"
						@update:rows="setGrades"
					/>
					<p v-if="errors(gradeMarks)" class="text-sm text-error">
						{{
							t(
								`มี ${errors(gradeMarks)} ช่องที่ไม่ถูกต้อง (สีแดง)`,
								`${errors(gradeMarks)} cells are wrong (red)`,
							)
						}}
					</p>
				</div>
			</section>
			<section v-if="form.distribution" class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">
						{{ t("การกระจายของเกรดและสถิติ", "Grade distribution and statistics") }}
					</h2>
					<p class="text-xs text-base-content/60">
						{{ t("ปรับปรุงเมื่อกดบันทึก", "Updated when you save.") }}
					</p>
					<div class="overflow-x-auto">
						<table class="table text-[15px]">
							<thead>
								<tr>
									<th>{{ t("ตอน", "Section") }}</th>
									<th v-for="g in form.distribution.grades" :key="g" class="text-center">
										{{ g }}
									</th>
									<th class="text-center">{{ t("รวม", "Total") }}</th>
									<th class="text-center">{{ t("เกรดเฉลี่ย", "Average grade") }}</th>
								</tr>
							</thead>
							<tbody>
								<tr
									v-for="s in [...form.distribution.sections, form.distribution.overall]"
									:key="s.section"
									:class="s.section === 'Total' ? 'font-semibold' : ''"
								>
									<td>{{ s.section === "Total" ? t("รวม", "Total") : s.section }}</td>
									<td v-for="g in form.distribution.grades" :key="g" class="text-center">
										{{ s.counts[g] }}
									</td>
									<td class="text-center">{{ s.total }}</td>
									<td class="text-center">{{ fmt(s.average) }}</td>
								</tr>
							</tbody>
						</table>
					</div>
					<div class="stats stats-vertical bg-base-200 md:stats-horizontal">
						<div class="stat py-2">
							<div class="stat-title">
								{{ t("จำนวน (ไม่รวม W, I, V)", "Students (no W, I, V)") }}
							</div>
							<div class="stat-value text-xl">{{ form.stats.count ?? "-" }}</div>
						</div>
						<div class="stat py-2">
							<div class="stat-title">{{ t("ค่าเฉลี่ย", "Mean") }}</div>
							<div class="stat-value text-xl">{{ fmt(form.stats.mean) }}</div>
						</div>
						<div class="stat py-2">
							<div class="stat-title">SD</div>
							<div class="stat-value text-xl">{{ fmt(form.stats.sd) }}</div>
						</div>
						<div class="stat py-2">
							<div class="stat-title">{{ t("ต่ำสุด", "Min") }}</div>
							<div class="stat-value text-xl">{{ fmt(form.stats.min) }}</div>
						</div>
						<div class="stat py-2">
							<div class="stat-title">{{ t("สูงสุด", "Max") }}</div>
							<div class="stat-value text-xl">{{ fmt(form.stats.max) }}</div>
						</div>
					</div>
				</div>
			</section>
		</template>

		<!-- 4. Discussion -->
		<template v-if="tab === 'discussion'">
			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">{{ t("สรุปผล", "Summary") }}</h2>
					<div class="overflow-x-auto">
						<table class="table text-[15px]">
							<thead>
								<tr>
									<th>CLO</th>
									<th v-for="i in LEVELS" :key="i" class="text-center">{{ i }}</th>
									<th class="text-center">n</th>
									<th class="text-center">{{ t("เฉลี่ย", "Average") }}</th>
									<th class="text-center">
										{{ t(`ร้อยละ ≥ ${form.pass_level}`, `% at ${form.pass_level}+`) }}
									</th>
									<th />
								</tr>
							</thead>
							<tbody>
								<tr v-for="c in clos" :key="c.clo_number">
									<td>
										CLO{{ c.clo_number }}
										<span v-if="c.pi_label" class="text-xs text-base-content/60"
											>({{ c.pi_label }})</span
										>
									</td>
									<td v-for="i in LEVELS" :key="i" class="text-center">
										{{ summaries[c.clo_number].counts[i] }}
									</td>
									<td class="text-center">{{ summaries[c.clo_number].total }}</td>
									<td class="text-center">{{ fmt(summaries[c.clo_number].average) }}</td>
									<td class="text-center">{{ fmt(summaries[c.clo_number].percent) }}</td>
									<td>
										<span
											v-if="!summaries[c.clo_number].total"
											class="text-base-content/50"
											>-</span
										>
										<span
											v-else-if="summaries[c.clo_number].passed"
											class="badge badge-success"
											>{{ t("ผ่าน", "Pass") }}</span
										>
										<span v-else class="badge badge-warning">{{
											t("ต่ำกว่าเกณฑ์", "Below")
										}}</span>
									</td>
								</tr>
							</tbody>
						</table>
					</div>
					<p v-if="form.distribution" class="text-sm">
						<span class="font-medium">{{ t("เกรด", "Grades") }}:</span>
						<span v-for="g in form.distribution.grades" :key="g" class="mx-1.5"
							>{{ g }} {{ form.distribution.overall.counts[g] }}</span
						>
						<span class="text-base-content/60">
							· {{ t("เกรดเฉลี่ย", "average grade") }}
							{{ fmt(form.distribution.overall.average) }}
						</span>
					</p>
					<p class="text-xs text-base-content/60">
						{{
							t(
								`CLO ผ่านเมื่อนักศึกษาได้ระดับ ${form.pass_level} ขึ้นไปไม่น้อยกว่า ${form.pass_rate}%`,
								`A CLO passes when at least ${form.pass_rate}% reach level ${form.pass_level}.`,
							)
						}}
					</p>
				</div>
			</section>

			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">{{ t("บทอภิปรายราย CLO", "Discussion per CLO") }}</h2>
					<p class="text-xs text-base-content/60">
						{{
							t(
								"ต้องกรอกสำหรับ CLO ที่ต่ำกว่าเกณฑ์ CLO อื่นไม่บังคับ",
								"Required for a CLO below the pass rate; optional for the others.",
							)
						}}
					</p>
					<label v-for="c in clos" :key="c.clo_number" class="block">
						<span class="text-sm font-medium">CLO{{ c.clo_number }}</span>
						<span v-if="below(c.clo_number)" class="ml-2 badge badge-sm badge-warning">{{
							t("ต่ำกว่าเกณฑ์: ต้องกรอก", "Below: required")
						}}</span>
						<textarea
							v-model="resultOf(c.clo_number).discussion"
							:disabled="ro"
							rows="3"
							class="textarea mt-1 w-full"
							:class="{
								'textarea-error': !ro && missingOf[c.clo_number].discussion,
							}"
						/>
					</label>
				</div>
			</section>

			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">
						{{ t("บทอภิปรายเพื่อการปรับปรุงกระบวนวิชา", "Discussion for course improvement") }}
					</h2>
					<p class="text-xs text-base-content/60">
						{{
							t(
								"สะท้อนจากทั้งผลการประเมิน CLO และผลการเรียน",
								"A reflection on both the CLO evaluation and the grades.",
							)
						}}
					</p>
					<textarea
						v-model="draft.course_discussion"
						:disabled="ro"
						rows="6"
						class="textarea w-full"
					/>
				</div>
			</section>
		</template>
	</div>
</template>
