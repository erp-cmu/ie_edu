<script setup lang="ts">
import { ApiError } from "@/lib/api";
import { t } from "@/lib/i18n";
import { computed } from "vue";

const props = defineProps<{ error: unknown }>();
const message = computed(() =>
	props.error instanceof Error ? props.error.message : t("เกิดข้อผิดพลาด", "Something went wrong."),
);
const isLink = computed(
	() =>
		props.error instanceof ApiError &&
		props.error.type !== "AlreadyAnswered" &&
		[401, 403, 404, 410].includes(props.error.status),
);
</script>

<template>
	<div role="alert" class="alert alert-error alert-soft">
		<div>
			<p class="whitespace-pre-line">{{ message }}</p>
			<p v-if="isLink" class="mt-1 text-sm">
				{{ t("กรุณาติดต่อเจ้าหน้าที่ภาควิชาเพื่อขอลิงก์ใหม่", "Please ask the department staff for a new link.") }}
			</p>
		</div>
	</div>
</template>
