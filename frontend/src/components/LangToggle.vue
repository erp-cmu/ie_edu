<script setup lang="ts">
import { lang } from "@/lib/i18n";
</script>

<template>
	<div class="join">
		<button class="btn join-item btn-sm" :class="{ 'btn-active': lang === 'th' }" @click="lang = 'th'">
			ไทย
		</button>
		<button class="btn join-item btn-sm" :class="{ 'btn-active': lang === 'en' }" @click="lang = 'en'">
			EN
		</button>
	</div>
</template>
