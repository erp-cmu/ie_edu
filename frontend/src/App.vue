<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import LangToggle from "./components/LangToggle.vue";
import { t } from "./lib/i18n";

// Pages with grids use the full width; reading pages (survey) stay in a narrow column.
const route = useRoute();
const wide = computed(() => Boolean(route.meta.wide));
</script>

<template>
	<div class="flex min-h-screen flex-col bg-base-200">
		<header class="navbar bg-primary px-4 text-primary-content shadow-sm">
			<div class="flex-1">
				<span class="text-lg font-semibold">{{
					t("ภาควิชาวิศวกรรมอุตสาหการ", "Industrial Engineering")
				}}</span>
			</div>
			<LangToggle />
		</header>
		<main class="mx-auto w-full flex-1 p-4" :class="wide ? 'max-w-none' : 'max-w-5xl'">
			<RouterView />
		</main>
		<footer class="p-4 text-center text-xs text-base-content/60">
			{{ t("คณะวิศวกรรมศาสตร์ มหาวิทยาลัยเชียงใหม่", "Faculty of Engineering, Chiang Mai University") }}
		</footer>
	</div>
</template>
