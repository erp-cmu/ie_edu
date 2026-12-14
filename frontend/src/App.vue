<script setup lang="ts">
import LangToggle from "./components/LangToggle.vue";
import { t } from "./lib/i18n";
</script>

<template>
	<div class="flex min-h-screen flex-col">
		<header class="navbar bg-base-100 px-4 shadow-sm">
			<div class="flex-1">
				<span class="text-lg font-semibold">{{ t("ภาควิชาวิศวกรรมอุตสาหการ", "Industrial Engineering") }}</span>
			</div>
			<LangToggle />
		</header>
		<main class="mx-auto w-full max-w-5xl flex-1 p-4">
			<RouterView />
		</main>
		<footer class="p-4 text-center text-xs text-base-content/60">
			{{ t("คณะวิศวกรรมศาสตร์ มหาวิทยาลัยเชียงใหม่", "Faculty of Engineering, Chiang Mai University") }}
		</footer>
	</div>
</template>
