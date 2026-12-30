<script setup lang="ts">
// Faculty form, opened by a lecturer's link for one course and one stage. Any lecturer saves; only the
// course coordinator submits. After submitting, the form is read-only until the staff reopen it.
import ErrorAlert from "@/components/ErrorAlert.vue";
import { useFacultyForm } from "@/composables/useFacultyForm";
import { pageHeader } from "@/lib/header";
import { pick, t } from "@/lib/i18n";
import ResultsForm from "@/pages/faculty/ResultsForm.vue";
import SyllabusForm from "@/pages/faculty/SyllabusForm.vue";
import { computed, onBeforeUnmount, ref, watchEffect } from "vue";

const props = defineProps<{ token: string }>();
const { query, data, draft, version, dirty, busy, error, notice, checked, save, submit } = useFacultyForm(
	props.token,
);

const coordinator = computed(() => data.value?.lecturers.find((l) => l.coordinator)?.name);
const stageLabel = computed(() =>
	data.value?.stage === "Results"
		? t("ผลการประเมิน (TABEE 2)", "Results (TABEE 2)")
		: t("แผนการสอน (TABEE 1)", "Syllabus (TABEE 1)"),
);
const pageTitle = computed(() =>
	data.value
		? `${stageLabel.value} - ${data.value.course?.name} (${data.value.semester}/${data.value.academic_year})`
		: "",
);
watchEffect(() => {
	if (pageTitle.value) document.title = pageTitle.value;
});
const STATUS: Record<string, [string, string]> = {
	"Syllabus Draft": ["แผนการสอน: กำลังกรอก", "Syllabus: in progress"],
	"Syllabus Submitted": ["แผนการสอน: ส่งแล้ว", "Syllabus: submitted"],
	"Results Draft": ["ผลการประเมิน: กำลังกรอก", "Results: in progress"],
	"Results Submitted": ["ผลการประเมิน: ส่งแล้ว", "Results: submitted"],
	Approved: ["อนุมัติแล้ว", "Approved"],
};
const statusLabel = computed(() => {
	const s = data.value?.status ?? "";
	return STATUS[s] ? t(...STATUS[s]) : s;
});
// the page bar names the form on every tab; the details are on the Overview tab
watchEffect(() => {
	pageHeader.value = data.value ? { title: pageTitle.value, status: statusLabel.value } : null;
});
onBeforeUnmount(() => (pageHeader.value = null));

// Word files are built from what is saved, so unsaved changes are saved first
const wordForms = computed(() =>
	data.value?.stage === "Results"
		? [
				["1", t("แผนการสอน (TABEE 1)", "Syllabus (TABEE 1)")],
				["2", t("ผลการประเมิน (TABEE 2)", "Results (TABEE 2)")],
			]
		: [["1", t("แผนการสอน (TABEE 1)", "Syllabus (TABEE 1)")]],
);
async function downloadWord(form: string) {
	if (data.value?.editable && dirty.value && !(await save())) return;
	const params = new URLSearchParams({ token: props.token, form });
	window.location.href = `/api/method/ie_edu.tabee.word.download_form?${params}`;
}

const confirmDialog = ref<HTMLDialogElement>();
async function askSubmit() {
	if (dirty.value && !(await save())) return;
	if (data.value?.problems.length) return;
	confirmDialog.value?.showModal();
}
async function confirmSubmit() {
	confirmDialog.value?.close();
	await submit();
	window.scrollTo({ top: 0, behavior: "smooth" });
}
</script>

<template>
	<div v-if="query.isPending.value" class="flex justify-center p-16">
		<span class="loading loading-lg loading-spinner" />
	</div>
	<ErrorAlert v-else-if="query.error.value" :error="query.error.value" />

	<div v-else-if="data && draft" class="space-y-4 pb-28">
		<div v-if="notice === 'submitted'" role="alert" class="alert alert-soft alert-success">
			{{ t("ส่งเรียบร้อยแล้ว ขอบคุณครับ/ค่ะ", "Submitted. Thank you.") }}
		</div>
		<ErrorAlert v-if="error" :error="error" />

		<component
			:is="data.stage === 'Syllabus' ? SyllabusForm : ResultsForm"
			:form="data"
			:draft="draft"
			:version="version"
			:checked="checked"
		>
			<template #overview>
				<div class="card bg-base-100 shadow-sm">
					<div class="card-body py-4">
						<h2 class="card-title">
							{{ data.course?.name }}
							{{ pick(data.course?.course_name_th, data.course?.course_name_en) }}
						</h2>
						<p class="text-sm text-base-content/70">
							{{ t("ภาคการศึกษา", "Semester") }} {{ data.semester }}/{{ data.academic_year }} ·
							{{ data.curriculum.name }}
						</p>
						<div class="flex flex-wrap items-center gap-2">
							<span class="text-sm text-base-content/70">{{ t("ผู้กรอก", "You are") }}</span>
							<span class="font-medium">{{ data.faculty.name }} ({{ data.faculty.id }})</span>
							<span v-if="data.is_coordinator" class="badge badge-accent">{{
								t("ผู้ประสานงานกระบวนวิชา", "Course coordinator")
							}}</span>
						</div>
						<p v-if="!data.is_coordinator" class="text-sm">
							<span class="text-base-content/70">{{
								t("ผู้ประสานงานกระบวนวิชา", "Course coordinator")
							}}</span>
							{{ coordinator ?? "-" }}
						</p>
						<div class="flex flex-wrap items-center gap-2">
							<span class="text-sm text-base-content/70">{{
								t("ดาวน์โหลด Word", "Download Word")
							}}</span>
							<button
								v-for="[form, label] in wordForms"
								:key="form"
								class="btn btn-outline btn-sm"
								:disabled="busy"
								@click="downloadWord(form)"
							>
								{{ label }}
							</button>
						</div>
						<p class="text-sm text-base-content/60">
							{{
								data.editable
									? t(
											"อาจารย์ผู้สอนทุกคนบันทึกได้หลายครั้ง ผู้ประสานงานกระบวนวิชาเป็นผู้กดส่ง เมื่อส่งแล้วจะแก้ไขไม่ได้",
											"Every lecturer can save as often as needed; the course coordinator submits. After submitting, the form cannot be changed.",
										)
									: t(
											"แบบฟอร์มนี้ส่งแล้ว หากต้องแก้ไข กรุณาติดต่อเจ้าหน้าที่",
											"This form has been submitted. To change it, please contact the staff.",
										)
							}}
						</p>
					</div>
				</div>
			</template>
		</component>

		<div
			v-if="data.editable"
			class="fixed inset-x-0 bottom-0 z-20 border-t border-base-300 bg-base-100/95 p-3 backdrop-blur"
		>
			<div class="mx-auto flex max-w-6xl flex-wrap items-center gap-3">
				<div class="min-w-0 flex-1 text-sm">
					<span v-if="dirty" class="text-warning">{{ t("ยังไม่ได้บันทึก", "Unsaved changes") }}</span>
					<span v-else-if="notice === 'saved'" class="text-success">{{
						t("บันทึกแล้ว", "Saved")
					}}</span>
					<details v-if="data.problems.length" class="text-base-content/70">
						<summary class="cursor-pointer">
							{{
								t(
									`ยังส่งไม่ได้: ${data.problems.length} รายการ`,
									`Not ready to submit: ${data.problems.length} items`,
								)
							}}
						</summary>
						<ul class="mt-1 list-disc pl-5">
							<li v-for="p in data.problems" :key="p">{{ p }}</li>
						</ul>
					</details>
					<details v-if="data.warnings?.length" class="text-warning">
						<summary class="cursor-pointer">
							{{
								t(
									`ข้อควรตรวจสอบ (ส่งได้): ${data.warnings.length} รายการ`,
									`Please check (does not stop the submit): ${data.warnings.length} items`,
								)
							}}
						</summary>
						<ul class="mt-1 list-disc pl-5 text-base-content/70">
							<li v-for="w in data.warnings" :key="w">{{ w }}</li>
						</ul>
					</details>
					<span v-if="!data.is_coordinator" class="block text-base-content/60">{{
						t(
							`ผู้ประสานงาน (${coordinator ?? "-"}) เป็นผู้กดส่ง`,
							`The coordinator (${coordinator ?? "-"}) submits.`,
						)
					}}</span>
				</div>
				<button class="btn" :disabled="busy || !dirty" @click="save">
					<span v-if="busy" class="loading loading-sm loading-spinner" />{{ t("บันทึก", "Save") }}
				</button>
				<button
					v-if="data.is_coordinator"
					class="btn btn-primary"
					:disabled="busy || (!dirty && data.problems.length > 0)"
					@click="askSubmit"
				>
					{{ t("ส่ง", "Submit") }}
				</button>
			</div>
		</div>

		<dialog ref="confirmDialog" class="modal">
			<div class="modal-box">
				<h3 class="text-lg font-semibold">{{ t("ยืนยันการส่ง", "Submit?") }}</h3>
				<p class="py-3">
					{{
						t(
							"เมื่อส่งแล้วจะแก้ไขไม่ได้ จนกว่าเจ้าหน้าที่จะเปิดให้แก้ไขอีกครั้ง",
							"After submitting, the form cannot be changed until the staff reopen it.",
						)
					}}
				</p>
				<div class="modal-action">
					<button class="btn" @click="confirmDialog?.close()">{{ t("ยกเลิก", "Cancel") }}</button>
					<button class="btn btn-primary" @click="confirmSubmit">{{ t("ส่ง", "Submit") }}</button>
				</div>
			</div>
		</dialog>
	</div>
</template>
