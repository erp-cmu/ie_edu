<script setup lang="ts">
// Reference rubric of the CLOs on a TABEE grid: the CLO's definition, then levels 0 to 4.
import type { CloRubric } from "@/lib/capstone";
import { pick, t } from "@/lib/i18n";

defineProps<{ rubrics: CloRubric[]; selected: string | null }>();
</script>

<template>
	<div class="card overflow-x-auto bg-base-100 shadow-sm">
		<table class="table text-[15px]">
			<thead>
				<tr>
					<th class="min-w-80">{{ t("ผลลัพธ์การเรียนรู้ (CLO)", "Learning outcome (CLO)") }}</th>
					<th v-for="level in 5" :key="level" class="min-w-60 text-center">
						{{ t("ระดับ", "Level") }} {{ level - 1 }}
					</th>
				</tr>
			</thead>
			<tbody>
				<tr
					v-for="r in rubrics"
					:key="r.field"
					class="align-top"
					:class="{ 'bg-secondary/10': r.field === selected }"
				>
					<td>
						<div class="font-semibold">{{ r.field }}</div>
						<div>{{ pick(r.info?.th, r.info?.en) }}</div>
						<div v-if="r.info?.artifact" class="mt-1 text-xs text-base-content/60">
							{{ t("ประเมินจาก", "Assessed on") }}: {{ r.info.artifact }}
						</div>
					</td>
					<template v-if="r.levels">
						<td v-for="l in r.levels" :key="l.level" class="whitespace-pre-line">
							{{ pick(l.th, l.en) }}
						</td>
					</template>
					<td v-else colspan="5" class="text-base-content/50">
						{{ t("ยังไม่มีเกณฑ์ ติดต่อเจ้าหน้าที่", "No rubric yet; please contact the staff.") }}
					</td>
				</tr>
			</tbody>
		</table>
	</div>
</template>
