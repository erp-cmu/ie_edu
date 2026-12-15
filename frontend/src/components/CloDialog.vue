<script setup lang="ts">
// The definition and rubric of one CLO, opened by clicking its column header in the sheet.
import LangToggle from "@/components/LangToggle.vue";
import type { CloRubric } from "@/lib/capstone";
import { pick, t } from "@/lib/i18n";
import { ref } from "vue";

const rubric = ref<CloRubric | null>(null);
const dialog = ref<HTMLDialogElement>();

defineExpose({
	open(r: CloRubric) {
		rubric.value = r;
		dialog.value?.showModal();
	},
});
</script>

<template>
	<dialog ref="dialog" class="modal">
		<div v-if="rubric" class="modal-box max-w-5xl text-[15px] leading-relaxed">
			<div class="flex items-center gap-3">
				<h3 class="flex-1 text-xl font-semibold">{{ rubric.field }}</h3>
				<LangToggle />
			</div>
			<p class="mt-1">{{ pick(rubric.info?.th, rubric.info?.en) }}</p>
			<p v-if="rubric.info?.artifact" class="mt-1 text-[15px] text-base-content/70">
				{{ t("ประเมินจาก", "Assessed on") }}: {{ rubric.info.artifact }}
			</p>
			<table v-if="rubric.levels" class="table mt-4 text-[15px]">
				<tbody>
					<tr v-for="l in [...rubric.levels].reverse()" :key="l.level" class="align-top">
						<th class="w-28 whitespace-nowrap">{{ t("ระดับ", "Level") }} {{ l.level }}</th>
						<td class="whitespace-pre-line">{{ pick(l.th, l.en) }}</td>
					</tr>
				</tbody>
			</table>
			<p v-else class="mt-3 text-base-content/60">
				{{ t("ยังไม่มีเกณฑ์ ติดต่อเจ้าหน้าที่", "No rubric yet; please contact the staff.") }}
			</p>
			<div class="modal-action">
				<form method="dialog">
					<button class="btn">{{ t("ปิด", "Close") }}</button>
				</form>
			</div>
		</div>
		<form method="dialog" class="modal-backdrop"><button>close</button></form>
	</dialog>
</template>
