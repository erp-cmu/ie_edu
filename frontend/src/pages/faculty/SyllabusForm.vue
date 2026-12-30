<script setup lang="ts">
// Syllabus stage (university form TABEE_1): what faculty write before the term. Course facts, lecturers
// and the PI of each CLO are read-only here; staff and the TABEE committee own them.
import DataGrid, { type GridRow } from "@/components/DataGrid.vue";
import { syllabusMissing, type Draft, type FacultyForm } from "@/lib/faculty";
import { pick, t } from "@/lib/i18n";
import TodoList from "@/pages/faculty/TodoList.vue";
import { computed, ref } from "vue";

// `checked` (Save was pressed) is passed to both forms; only the results form outlines empty fields
const props = defineProps<{ form: FacultyForm; draft: Draft; version: number; checked: boolean }>();
const ro = computed(() => !props.form.editable);

// tabs follow the parts of the university form TABEE_1
type Tab = "p12" | "p3" | "p4" | "p5";
const tab = ref<"overview" | Tab>("overview");
const TABS: { key: Tab; th: string; en: string }[] = [
	{ key: "p12", th: "ส่วนที่ 1-2 ข้อมูลทั่วไปและทรัพยากร", en: "Parts 1-2 General information and materials" },
	{ key: "p3", th: "ส่วนที่ 3 CLO และแผนการสอน", en: "Part 3 CLOs and planning" },
	{ key: "p4", th: "ส่วนที่ 4 Curriculum Mapping", en: "Part 4 Curriculum mapping" },
	{ key: "p5", th: "ส่วนที่ 5 การประเมินผล", en: "Part 5 Course assessment" },
];

/** required items still missing per tab (tab badges and the to-do list); Part 4 is read-only */
const red = computed<Record<Tab, number>>(() => {
	const m = syllabusMissing(props.draft);
	return {
		p12: 0,
		p3: Number(m.noClos) + m.wording.length,
		p4: 0,
		p5: Number(m.percent) + m.unplanned.length,
	};
});
const todo = computed(() =>
	TABS.filter((x) => x.key !== "p4").map((x) => ({
		key: x.key,
		label: t(x.th, x.en),
		red: red.value[x.key],
		amber: 0,
		note: x.key === "p12" && t("ไม่บังคับ", "Optional"),
	})),
);

const STANDARD_POLICIES = [
	"Final grades will be awarded based on accumulated score with percentages as given above. Grade boundaries are calculated based on mean and standard deviation of all students.",
	"ใช้การตัดเกรดแบบอิงกลุ่ม โดยปรับสเกลคะแนนเพื่อให้ค่าเฉลี่ยเกรดของผู้เรียนอยู่ในระดับที่สอดคล้องกับมาตรฐานของกระบวนวิชาเอกอื่น ๆ ในหลักสูตร",
];

const course = computed(() => props.form.course ?? {});
const generalInfo = computed(() => [
	{ label: t("รหัสกระบวนวิชา", "Course code"), value: course.value.name },
	{
		label: t("ชื่อกระบวนวิชา", "Course name"),
		value: [course.value.course_name_th, course.value.course_name_en].filter(Boolean).join(" / ") || "-",
	},
	{
		label: t("หน่วยกิต", "Credits"),
		value:
			[course.value.credits, course.value.credit_hours]
				.filter((v) => v !== null && v !== undefined && v !== "")
				.join(" ") || "-",
	},
	{ label: t("ประเภทกระบวนวิชา", "Course type"), value: course.value.course_type || "-" },
	{ label: t("ลักษณะกระบวนวิชา", "Teaching method"), value: methods.value || "-" },
	{ label: t("รูปแบบการประเมินผล", "Assessment"), value: course.value.grading_type || "-" },
	{ label: t("เงื่อนไขที่ต้องผ่านก่อน", "Prerequisite"), value: course.value.prerequisite || t("ไม่มี", "None") },
	{
		label: t("หลักสูตร", "Curriculum"),
		value:
			pick(props.form.curriculum.curriculum_name_th, props.form.curriculum.curriculum_name_en) ||
			props.form.curriculum.name,
	},
	{ label: t("ภาคการศึกษา", "Semester"), value: `${props.form.semester}/${props.form.academic_year}` },
]);
const methods = computed(() =>
	[
		course.value.is_lecture && t("บรรยาย", "Lecture"),
		course.value.is_laboratory && t("ปฏิบัติการ", "Laboratory"),
		course.value.is_practice && t("ฝึกปฏิบัติ", "Practice"),
		course.value.is_cooperative && t("สหกิจศึกษา", "Co-operative education"),
	]
		.filter(Boolean)
		.join(", "),
);

// Faculty add their own CLOs (no PI); a new one takes a number above every CLO the page started with,
// and the server numbers it on save. CLOs with a PI come from the committee and stay.
function addClo() {
	const used = [...props.form.clos, ...props.draft.clos].map((c) => c.clo_number);
	props.draft.clos.push({
		clo_number: Math.max(0, ...used) + 1,
		new: true,
		pi: null,
		pi_label: null,
		po: null,
		pi_th: null,
		pi_en: null,
		clo_th: null,
		clo_en: null,
	});
}
function removeClo(n: number) {
	props.draft.clos = props.draft.clos.filter((c) => c.clo_number !== n);
}

const planColumns = computed(() => [
	{
		key: "assessment_tool",
		title: t("เครื่องมือการประเมิน", "Assessment tool"),
		type: "dropdown" as const,
		source: props.form.tools,
		width: 220,
	},
	{ key: "percentage", title: t("ร้อยละ", "%"), type: "number" as const, width: 80 },
	{
		key: "clo_numbers",
		title: t("CLO (เช่น 1,2)", "CLOs (e.g. 1,2)"),
		width: 130,
		align: "center" as const,
	},
	{ key: "note", title: t("หมายเหตุ", "Note"), width: 260 },
]);
const planTotal = computed(() =>
	props.draft.assessment_plan.reduce((a, r) => a + (Number(r.percentage) || 0), 0),
);

const scheduleColumns = computed(() => [
	{ key: "week", title: t("สัปดาห์ที่", "Week"), width: 80, align: "center" as const },
	{ key: "topic", title: t("หัวข้อ", "Topic"), width: 420 },
	{ key: "lecture_hours", title: t("ชม. บรรยาย", "Lecture h"), type: "number" as const, width: 100 },
	{ key: "lab_hours", title: t("ชม. ปฏิบัติการ", "Lab h"), type: "number" as const, width: 110 },
	{ key: "note", title: t("หมายเหตุ", "Note"), width: 220 },
]);
const hours = computed(() => ({
	lecture: props.draft.schedule.reduce((a, r) => a + (Number(r.lecture_hours) || 0), 0),
	lab: props.draft.schedule.reduce((a, r) => a + (Number(r.lab_hours) || 0), 0),
}));

// the grids report plain rows; keep the draft's arrays
const setPlan = (rows: GridRow[]) =>
	(props.draft.assessment_plan = rows as unknown as Draft["assessment_plan"]);
const setSchedule = (rows: GridRow[]) => (props.draft.schedule = rows as unknown as Draft["schedule"]);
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
				v-for="x in TABS"
				:key="x.key"
				role="tab"
				type="button"
				class="tab gap-2"
				:class="{ 'tab-active': tab === x.key }"
				@click="tab = x.key"
			>
				{{ t(x.th, x.en) }}
				<span v-if="!ro && red[x.key]" class="badge badge-sm badge-error">{{ red[x.key] }}</span>
			</button>
		</div>
		<!-- Overview: course details and what is left to do -->
		<template v-if="tab === 'overview'">
			<slot name="overview" />
			<TodoList v-if="!ro" :items="todo" :problems="form.problems" @go="(k) => (tab = k)" />
		</template>

		<template v-if="tab === 'p12'">
			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">{{ t("ส่วนที่ 1 ข้อมูลทั่วไป", "Part 1 General information") }}</h2>
					<table class="table w-full table-sm text-[15px]">
						<tbody>
							<tr v-for="row in generalInfo" :key="row.label">
								<th class="w-1/4 font-medium text-base-content/70">{{ row.label }}</th>
								<td>{{ row.value }}</td>
							</tr>
							<tr>
								<th class="w-1/4 font-medium text-base-content/70">
									{{ t("อาจารย์ผู้สอน", "Lecturers") }}
								</th>
								<td>
									<span v-for="(l, i) in form.lecturers" :key="l.faculty">
										{{ i ? ", " : "" }}{{ l.name }}
										<span v-if="l.coordinator" class="text-base-content/60"
											>({{ t("ผู้ประสานงานกระบวนวิชา", "course coordinator") }})</span
										>
									</span>
								</td>
							</tr>
						</tbody>
					</table>
					<p class="text-xs text-base-content/60">
						{{
							t(
								"หากข้อมูลส่วนนี้ไม่ถูกต้อง กรุณาแจ้งเจ้าหน้าที่",
								"If anything here is wrong, please tell the staff.",
							)
						}}
					</p>
					<label class="mt-2 block">
						<span class="text-sm font-medium">{{
							t("สถานที่ (ตอนเรียน ห้อง วันและเวลา)", "Venues (section, room, day and time)")
						}}</span>
						<textarea
							v-model="draft.venues"
							:disabled="ro"
							rows="3"
							class="textarea mt-1 w-full"
						/>
					</label>
				</div>
			</section>

			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">
						{{ t("ส่วนที่ 2 ทรัพยากรประกอบการเรียนการสอน", "Part 2 Course materials") }}
					</h2>
					<div class="grid gap-4">
						<label class="block">
							<span class="text-sm font-medium">{{
								t("ตำราและเอกสารหลัก (บรรทัดละรายการ)", "Main references (one per line)")
							}}</span>
							<textarea
								v-model="draft.references_main"
								:disabled="ro"
								rows="4"
								class="textarea mt-1 w-full"
							/>
						</label>
						<label class="block">
							<span class="text-sm font-medium">{{
								t("เอกสารแนะนำ (บรรทัดละรายการ)", "Recommended documents (one per line)")
							}}</span>
							<textarea
								v-model="draft.references_recommended"
								:disabled="ro"
								rows="4"
								class="textarea mt-1 w-full"
							/>
						</label>
					</div>
				</div>
			</section>
		</template>
		<template v-if="tab === 'p3'">
			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">
						{{ t("ส่วนที่ 3 ผลลัพธ์การเรียนรู้และแผนการสอน", "Part 3 Learning outcomes and planning") }}
					</h2>
					<p class="text-sm text-base-content/70">
						{{ pick(course.description_th, course.description_en) }}
					</p>
					<h3 class="mt-2 font-semibold">
						{{ t("ผลลัพธ์การเรียนรู้ของกระบวนวิชา (CLO)", "Course learning outcomes (CLO)") }}
					</h3>
					<div
						v-for="c in draft.clos"
						:key="c.clo_number"
						class="rounded-box border border-base-300 p-3"
					>
						<div class="flex flex-wrap items-baseline gap-2">
							<span class="font-semibold">CLO{{ c.clo_number }}</span>
							<span v-if="c.pi_label" class="badge badge-secondary">{{ c.pi_label }}</span>
							<span v-else class="badge badge-ghost">{{ t("ไม่มี PI", "No PI") }}</span>
							<button
								v-if="!ro && !c.pi"
								class="btn ml-auto btn-ghost btn-xs"
								type="button"
								@click="removeClo(c.clo_number)"
							>
								{{ t("ลบ", "Remove") }}
							</button>
							<span v-if="c.po" class="text-xs text-base-content/60">{{
								c.po.split("-").pop()
							}}</span>
						</div>
						<p v-if="c.pi" class="mt-1 text-sm text-base-content/70">
							{{ pick(c.pi_th, c.pi_en) }}
						</p>
						<div class="mt-2 grid gap-2 md:grid-cols-2">
							<textarea
								v-model="c.clo_th"
								:disabled="ro"
								rows="2"
								class="textarea w-full"
								:placeholder="t('CLO ภาษาไทย', 'CLO in Thai')"
							/>
							<textarea
								v-model="c.clo_en"
								:disabled="ro"
								rows="2"
								class="textarea w-full"
								:placeholder="t('CLO ภาษาอังกฤษ', 'CLO in English')"
							/>
						</div>
					</div>
					<div v-if="!ro" class="flex flex-wrap items-center gap-3">
						<button class="btn btn-sm" type="button" @click="addClo">
							+ {{ t("เพิ่ม CLO (ไม่มี PI)", "Add CLO (no PI)") }}
						</button>
						<span class="text-xs text-base-content/60">{{
							t(
								"CLO ที่อาจารย์เพิ่มเอง: มีเกณฑ์และผลการประเมินเหมือน CLO อื่น แต่ไม่นำไปคำนวณค่า PI",
								"CLOs you add get a rubric and results like the others, but never count toward PI values.",
							)
						}}</span>
					</div>

					<h3 class="mt-4 font-semibold">{{ t("แผนการสอนรายสัปดาห์", "Weekly schedule") }}</h3>
					<DataGrid
						:columns="scheduleColumns"
						:rows="draft.schedule as any"
						:version="version"
						:read-only="ro"
						@update:rows="setSchedule"
					/>
					<p class="text-sm">
						{{ t("รวม", "Total") }}: {{ t("บรรยาย", "lecture") }} {{ hours.lecture }}
						{{ t("ชม.", "h") }}, {{ t("ปฏิบัติการ", "lab") }} {{ hours.lab }} {{ t("ชม.", "h") }}
					</p>
				</div>
			</section>
		</template>
		<template v-if="tab === 'p5'">
			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">{{ t("ส่วนที่ 5 การประเมินผล", "Part 5 Course assessment") }}</h2>
					<p class="text-xs text-base-content/60">
						{{
							t(
								"เครื่องมือหนึ่งวัดได้หลาย CLO (เช่น 1,2) หรือไม่วัด CLO เลยก็ได้ ใช้เครื่องมือเดิมหลายแถวได้ โดยใส่หมายเหตุเพื่อแยก",
								"A tool may measure several CLOs (1,2) or none; the same tool may take several rows, told apart by the note.",
							)
						}}
					</p>
					<DataGrid
						:columns="planColumns"
						:rows="draft.assessment_plan as any"
						:version="version"
						:read-only="ro"
						@update:rows="setPlan"
					/>
					<p class="text-sm" :class="planTotal === 100 ? '' : 'text-warning'">
						{{ t("รวม", "Total") }} {{ planTotal }}%<span v-if="planTotal !== 100">
							· {{ t("ต้องรวมได้ 100%", "must add up to 100%") }}</span
						>
					</p>
					<label class="mt-2 block">
						<span class="text-sm font-medium">{{ t("เกณฑ์การประเมิน", "Grading policy") }}</span>
						<textarea
							v-model="draft.grading_policy"
							:disabled="ro"
							rows="3"
							class="textarea mt-1 w-full"
						/>
					</label>
					<div v-if="!ro" class="flex flex-wrap gap-2">
						<span class="text-xs text-base-content/60">{{
							t("ข้อความมาตรฐาน:", "Standard text:")
						}}</span>
						<button
							v-for="(p, i) in STANDARD_POLICIES"
							:key="i"
							class="btn btn-xs"
							type="button"
							@click="draft.grading_policy = p"
						>
							{{ i === 0 ? "English" : "ไทย" }}
						</button>
					</div>
				</div>
			</section>
		</template>

		<!-- Part 4: CLO-PO mapping, read-only (the PI of each CLO decides its PO) -->
		<template v-if="tab === 'p4'">
			<section class="card bg-base-100 shadow-sm">
				<div class="card-body">
					<h2 class="card-title">
						{{ t("ส่วนที่ 4 การพัฒนาผลการเรียนรู้ตาม Curriculum Mapping", "Part 4 Curriculum mapping") }}
					</h2>
					<p class="text-xs text-base-content/60">
						{{
							t(
								"แสดงอัตโนมัติจาก PI ของแต่ละ CLO (กำหนดโดยคณะกรรมการ TABEE)",
								"Shown from the PI of each CLO (set by the TABEE committee).",
							)
						}}
					</p>
					<div class="overflow-x-auto">
						<table class="table table-sm text-[15px]">
							<thead>
								<tr>
									<th>CLO</th>
									<th v-for="po in form.pos" :key="po.name" class="text-center">
										{{ po.label }}
									</th>
								</tr>
							</thead>
							<tbody>
								<tr v-for="c in draft.clos" :key="c.clo_number">
									<td class="max-w-md">
										<span class="font-medium">CLO{{ c.clo_number }}</span>
										<span v-if="c.pi_label" class="text-base-content/60">
											({{ c.pi_label }})</span
										>
										<span v-else class="text-base-content/60">
											({{ t("ไม่มี PI", "no PI") }})</span
										>
										<div class="text-sm text-base-content/70">
											{{ pick(c.clo_th, c.clo_en) }}
										</div>
									</td>
									<td v-for="po in form.pos" :key="po.name" class="text-center text-lg">
										{{ c.po === po.name ? "●" : "" }}
									</td>
								</tr>
							</tbody>
						</table>
					</div>
					<h3 class="mt-4 font-semibold">
						{{ t("ความสามารถที่คาดหวังให้บัณฑิตพึงมีเมื่อจบการศึกษา (PO)", "Program outcomes (PO)") }}
					</h3>
					<dl class="space-y-2 text-sm">
						<div v-for="po in form.pos" :key="po.name" class="flex gap-3">
							<dt class="w-12 shrink-0 font-semibold">{{ po.label }}</dt>
							<dd>{{ pick(po.description_th, po.description_en) }}</dd>
						</div>
					</dl>
				</div>
			</section>
		</template>
	</div>
</template>
