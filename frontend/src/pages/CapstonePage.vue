<script setup lang="ts">
import ErrorAlert from "@/components/ErrorAlert.vue";
import CloDialog from "@/components/CloDialog.vue";
import RubricTable from "@/components/RubricTable.vue";
import SheetGrid from "@/components/SheetGrid.vue";
import { roleLabel, useEvaluatorSheet } from "@/composables/useEvaluatorSheet";
import { cloRubrics, submissionUrl, type Sheet } from "@/lib/capstone";
import { t } from "@/lib/i18n";
import { computed, ref, watch } from "vue";

const props = defineProps<{ token: string }>();
const sheet = useEvaluatorSheet(props.token);
const { query, data, sections, status, problems, notice, busy, unsaved } = sheet;

// one tab per role; no tabs when the person has a single role
const activeRole = ref<string | null>(null);
watch(sections, (secs) => {
	if (!secs.some((s) => s.role === activeRole.value)) activeRole.value = secs[0]?.role ?? null;
});
const active = computed(() => sections.value.find((s) => s.role === activeRole.value));

// rubric rows of a TABEE grid (from any sheet of the section that has one) and the selected CLO
const selectedField = ref<string | null>(null);
const cloDialog = ref<InstanceType<typeof CloDialog>>();
const openClo = (sheets: Sheet[], field: string) => cloDialog.value?.open(cloRubrics(sheets, [field])[0]);
const guidelinesFor = (sheets: Sheet[], fields: string[]) =>
	fields
		.map((field) => ({ field, text: sheets.map((s) => s.guidelines[field]).find(Boolean) }))
		.filter((g) => g.text);

const confirmDialog = ref<HTMLDialogElement>();
const toSubmit = ref<Sheet | null>(null);

function askSubmit(s: Sheet) {
	if (!sheet.readyToSubmit(s)) return;
	toSubmit.value = s;
	confirmDialog.value?.showModal();
}

async function confirmSubmit() {
	if (toSubmit.value) await sheet.submit(toSubmit.value);
	confirmDialog.value?.close();
}
</script>

<template>
	<div v-if="query.isPending.value" class="flex justify-center p-16">
		<span class="loading loading-lg loading-spinner" />
	</div>

	<ErrorAlert v-else-if="query.error.value" :error="query.error.value" />

	<div v-else-if="data" class="space-y-4 pb-24">
		<div class="card bg-base-100 shadow-sm">
			<div class="card-body py-4">
				<h1 class="card-title text-xl">
					{{ t("แบบประเมินโครงงาน", "Capstone evaluation") }} · {{ data.round_type }}
				</h1>
				<div class="flex flex-wrap items-center gap-2">
					<span class="text-sm text-base-content/70">{{ t("ผู้ประเมิน", "Evaluator") }}</span>
					<span class="badge h-auto py-1.5 text-base badge-lg font-medium badge-primary">
						{{ data.evaluator }} ({{ data.evaluator_id }})
					</span>
				</div>
				<p class="text-sm text-base-content/60">
					{{
						t(
							"กรอกในตาราง (วางจาก Excel ได้) กดบันทึกได้หลายครั้ง แล้วกดส่งทีละกลุ่มเมื่อครบ ส่งแล้วแก้ไขไม่ได้",
							"Fill in the sheet (pasting from Excel works). Save as often as you like, then submit each group when complete. Submitted groups cannot be changed.",
						)
					}}
				</p>
			</div>
		</div>

		<div v-if="!sections.length" class="alert">
			{{ t("ไม่มีรายการให้ประเมินในลิงก์นี้", "There is nothing to evaluate on this link.") }}
		</div>

		<div v-if="sections.length > 1" role="tablist" class="tabs-lift tabs">
			<button
				v-for="sec in sections"
				:key="sec.role"
				role="tab"
				class="tab gap-2"
				:class="{ 'tab-active': sec.role === activeRole }"
				@click="activeRole = sec.role"
			>
				{{ roleLabel(sec.role) }}
				<span v-if="sheet.unsavedIn(sec.sheets)" class="badge badge-sm badge-warning">
					{{ sheet.unsavedIn(sec.sheets) }}
				</span>
			</button>
		</div>

		<template v-if="active">
			<h2 v-if="sections.length === 1" class="text-lg font-semibold">{{ roleLabel(active.role) }}</h2>

			<div class="card overflow-x-auto bg-base-100 shadow-sm">
				<table class="table table-sm">
					<thead>
						<tr>
							<th>{{ t("กลุ่ม", "Group") }}</th>
							<th>{{ t("เลขที่เอกสาร", "Document IDs") }}</th>
							<th>{{ t("ไฟล์", "Files") }}</th>
							<th>{{ t("สถานะ", "Status") }}</th>
							<th />
						</tr>
					</thead>
					<tbody>
						<template v-for="s in active.sheets" :key="s.evaluation">
							<tr>
								<td>
									<div class="font-medium">{{ s.sections }}</div>
									<div class="text-sm text-base-content/70">{{ s.project_title }}</div>
								</td>
								<td>
									<table class="text-xs text-base-content/70">
										<tbody>
											<tr>
												<th class="pr-2 text-left font-normal">
													{{ t("กลุ่ม", "Group") }}
												</th>
												<td class="font-mono">{{ s.group }}</td>
											</tr>
											<tr>
												<th class="pr-2 text-left font-normal">
													{{ t("รอบ", "Round") }}
												</th>
												<td class="font-mono">{{ s.round }}</td>
											</tr>
											<tr
												:title="
													t(
														'ผลประเมินบันทึกลงเอกสารนี้',
														'The values are saved in this document',
													)
												"
											>
												<th class="pr-2 text-left font-normal">
													{{ t("ผลประเมิน", "Evaluation") }}
												</th>
												<td class="font-mono">{{ s.evaluation }}</td>
											</tr>
										</tbody>
									</table>
								</td>
								<td>
									<div class="flex flex-wrap gap-1">
										<a
											v-for="f in s.submissions"
											:key="f.name"
											class="badge badge-outline hover:badge-primary"
											:href="submissionUrl(token, f.name)"
											target="_blank"
										>
											{{ f.document_type }}
										</a>
										<span
											v-if="!s.submissions.length"
											class="text-sm text-base-content/50"
											>-</span
										>
									</div>
								</td>
								<td class="whitespace-nowrap">
									<span
										v-if="status.get(s.evaluation) === 'Submitted'"
										class="badge badge-success"
									>
										{{ t("ส่งแล้ว", "Submitted") }}
									</span>
									<span v-else-if="!s.round_open" class="badge">{{
										t("ปิดรอบแล้ว", "Round closed")
									}}</span>
									<span v-else class="badge badge-ghost">
										{{
											t(
												`เหลือ ${sheet.missingIn(s)} ช่อง`,
												`${sheet.missingIn(s)} to fill`,
											)
										}}
									</span>
								</td>
								<td class="text-right">
									<button
										v-if="!sheet.isLocked(s)"
										class="btn btn-primary btn-sm"
										:disabled="busy"
										@click="askSubmit(s)"
									>
										{{ t("ส่ง", "Submit") }}
									</button>
								</td>
							</tr>
							<tr v-if="problems.get(s.evaluation)">
								<td colspan="5" class="whitespace-pre-line text-error">
									{{ problems.get(s.evaluation) }}
								</td>
							</tr>
						</template>
					</tbody>
				</table>
			</div>

			<section v-for="p in active.parts" :key="p.part" class="space-y-2">
				<h3 class="flex items-baseline gap-2 font-semibold">
					<span class="badge" :class="p.part === 'ie' ? 'badge-primary' : 'badge-secondary'">
						{{ p.part === "ie" ? "IE-Project" : "TABEE" }}
					</span>
					<span v-if="p.part === 'ie'">{{ t("ผลการประเมินโครงงาน", "Project evaluation") }}</span>
					<span v-else>{{
						t("ผลลัพธ์การเรียนรู้ (CLO) ให้คะแนน 0 ถึง 4", "Course learning outcomes (CLO), 0 to 4")
					}}</span>
				</h3>
				<div class="card bg-base-100 p-4 shadow-sm">
					<SheetGrid
						:key="`${active.role}-${p.part}`"
						:grid="p.grid"
						:options="data.options"
						:locked="sheet.locked.value"
						:marks="sheet.marks.value"
						:value="sheet.cellValue"
						@change="sheet.change"
						@select="selectedField = $event"
						@header="openClo(active.sheets, $event)"
					/>
				</div>
				<div class="space-y-1 text-sm text-base-content/70">
					<template v-if="p.part === 'ie'">
						<p
							v-for="g in guidelinesFor(
								active.sheets,
								p.grid.columns.map((c) => c.field),
							)"
							:key="g.field"
							class="whitespace-pre-line"
						>
							<span class="font-medium">{{ g.field }}</span>: {{ g.text }}
						</p>
						<p v-if="p.grid.rows.some((r) => r.student)">
							{{
								t(
									"ให้คะแนนนักศึกษาทีละคน ถ้าต้องการค่าเดียวกัน คัดลอกแล้ววาง หรือลากมุมช่องลงมา",
									"Grade each student. To give several the same value, copy and paste it, or drag the corner of the cell down.",
								)
							}}
						</p>
					</template>
					<template v-else>
						<p>
							{{
								t(
									"ให้คะแนน 0 ถึง 4 (ทศนิยมได้) คลิกหัวคอลัมน์ CLO เพื่อดูเกณฑ์",
									"Score 0 to 4 (decimals allowed). Click a CLO column header to see its rubric.",
								)
							}}
						</p>
					</template>
				</div>
				<h3
					v-if="p.part === 'tabee'"
					class="mt-6 border-t border-base-300 pt-4 text-lg font-semibold"
				>
					{{ t("รายละเอียด CLO", "CLO Details") }}
				</h3>
				<RubricTable
					v-if="p.part === 'tabee'"
					:rubrics="
						cloRubrics(
							active.sheets,
							p.grid.columns.map((c) => c.field),
						)
					"
					:selected="selectedField"
				/>
			</section>
		</template>

		<div class="fixed inset-x-0 bottom-0 z-20 border-t border-base-300 bg-base-100/95 p-3 backdrop-blur">
			<div class="flex items-center gap-3 px-1">
				<span class="flex-1 text-sm">
					<span v-if="notice" class="mr-2 text-success">{{ notice }}</span>
					<template v-if="unsaved">{{
						t(`ยังไม่บันทึก ${unsaved} ช่อง`, `${unsaved} unsaved changes`)
					}}</template>
				</span>
				<button class="btn btn-primary" :disabled="busy || !unsaved" @click="sheet.saveAll">
					<span v-if="busy" class="loading loading-sm loading-spinner" />
					{{ t("บันทึก", "Save") }}
				</button>
			</div>
		</div>

		<CloDialog ref="cloDialog" />

		<dialog ref="confirmDialog" class="modal">
			<div class="modal-box">
				<h3 class="text-lg font-semibold">
					{{ t("ยืนยันการส่ง", "Submit this evaluation?") }} {{ toSubmit?.sections }}
				</h3>
				<p class="py-3">
					{{
						t("ส่งแล้วจะแก้ไขไม่ได้ ต้องติดต่อเจ้าหน้าที่", "After submitting, only the staff can reopen it.")
					}}
				</p>
				<div class="modal-action">
					<form method="dialog">
						<button class="btn">{{ t("ยกเลิก", "Cancel") }}</button>
					</form>
					<button class="btn btn-primary" :disabled="busy" @click="confirmSubmit">
						<span v-if="busy" class="loading loading-sm loading-spinner" />
						{{ t("ส่ง", "Submit") }}
					</button>
				</div>
			</div>
			<form method="dialog" class="modal-backdrop"><button>close</button></form>
		</dialog>
	</div>
</template>
