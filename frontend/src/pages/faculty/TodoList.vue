<script setup lang="ts" generic="K extends string">
// Overview tab: what each form tab still needs, counted live as on the tab badges. Click to go there.
import { t } from "@/lib/i18n";
import { computed } from "vue";

const props = defineProps<{
	items: {
		key: K;
		label: string;
		/** stops the submit */
		red: number;
		/** to check; does not stop the submit */
		amber: number;
		/** shown instead of "nothing missing" */
		note?: string | false;
	}[];
	/** the server's list of what stops the submit, as of the last save */
	problems: string[];
}>();
const emit = defineEmits<{ go: [key: K] }>();
const clear = computed(() => props.items.every((x) => !x.red));
</script>

<template>
	<section class="card bg-base-100 shadow-sm">
		<div class="card-body">
			<h2 class="card-title">{{ t("สิ่งที่ต้องทำ", "To do") }}</h2>
			<ul class="divide-y divide-base-300">
				<li v-for="x in items" :key="x.key">
					<button
						type="button"
						class="flex w-full cursor-pointer flex-wrap items-center gap-2 px-2 py-3 text-left hover:bg-base-200"
						@click="emit('go', x.key)"
					>
						<span class="flex-1 font-medium">{{ x.label }}</span>
						<span v-if="x.red" class="badge badge-error">
							{{ t(`ต้องแก้ ${x.red} รายการ`, `${x.red} to complete`) }}
						</span>
						<span v-if="x.amber" class="badge badge-warning">
							{{ t(`ควรตรวจสอบ ${x.amber} รายการ`, `${x.amber} to check`) }}
						</span>
						<template v-if="!x.red && !x.amber">
							<span v-if="x.note" class="text-sm text-base-content/60">{{ x.note }}</span>
							<span v-else class="text-sm text-success">
								✓ {{ t("ไม่มีรายการค้าง", "Nothing missing") }}
							</span>
						</template>
						<span aria-hidden="true" class="text-base-content/50">›</span>
					</button>
				</li>
			</ul>
			<p v-if="clear && problems.length" class="text-sm text-warning">
				{{
					t(
						"ยังมีรายการใน “ยังส่งไม่ได้” ด้านล่าง ระบบจะตรวจอีกครั้งเมื่อกดบันทึก",
						"There are still items under “Not ready to submit” below. They are checked again when you save.",
					)
				}}
			</p>
		</div>
	</section>
</template>
