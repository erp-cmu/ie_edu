<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import LangToggle from "./components/LangToggle.vue";
import { pageHeader } from "./lib/header";
import { t } from "./lib/i18n";

// Pages with grids use the full width; reading pages (survey) stay in a narrow column.
const route = useRoute();
const wide = computed(() => Boolean(route.meta.wide));
</script>

<template>
	<div class="flex min-h-screen flex-col bg-base-200">
		<header class="navbar bg-primary px-4 text-primary-content shadow-sm">
			<div
				v-if="pageHeader"
				class="mr-3 flex min-w-0 flex-1 flex-wrap items-center justify-between gap-x-3 gap-y-1"
			>
				<h1 class="text-lg font-semibold">{{ pageHeader.title }}</h1>
				<span v-if="pageHeader.status" class="badge badge-outline">{{ pageHeader.status }}</span>
			</div>
			<div v-else class="flex-1">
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
			<template v-if="pageHeader">
				{{ t("ภาควิชาวิศวกรรมอุตสาหการ", "Department of Industrial Engineering") }} ·
			</template>
			{{ t("คณะวิศวกรรมศาสตร์ มหาวิทยาลัยเชียงใหม่", "Faculty of Engineering, Chiang Mai University") }}
		</footer>
	</div>
</template>
