<script setup lang="ts">
import { t } from "@/lib/i18n";
</script>

<template>
	<div class="card bg-base-100 shadow-sm">
		<div class="card-body">
			<h1 class="card-title">{{ t("ไม่พบหน้านี้", "Page not found") }}</h1>
			<RouterLink to="/" class="link">{{ t("กลับหน้าแรก", "Back to start") }}</RouterLink>
		</div>
	</div>
</template>
