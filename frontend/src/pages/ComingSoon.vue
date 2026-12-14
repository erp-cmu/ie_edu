<script setup lang="ts">
import { t } from "@/lib/i18n";

defineProps<{ what: [string, string] }>();
</script>

<template>
	<div class="card bg-base-100 shadow-sm">
		<div class="card-body">
			<h1 class="card-title">{{ t(what[0], what[1]) }}</h1>
			<p>{{ t("หน้านี้ยังไม่เปิดใช้งาน", "This page is not available yet.") }}</p>
		</div>
	</div>
</template>
