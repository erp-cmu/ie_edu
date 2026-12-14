import { createRouter, createWebHistory } from "vue-router";

export const router = createRouter({
	history: createWebHistory("/edu/"),
	routes: [
		{ path: "/", component: () => import("./pages/HomePage.vue") },
		{ path: "/survey/:token", component: () => import("./pages/SurveyPage.vue"), props: true },
		{
			path: "/capstone/:token",
			component: () => import("./pages/ComingSoon.vue"),
			props: { what: ["แบบประเมินโครงงาน", "Capstone evaluation"] },
		},
		{
			path: "/faculty/:token",
			component: () => import("./pages/ComingSoon.vue"),
			props: { what: ["แบบฟอร์มอาจารย์", "Faculty form"] },
		},
		{ path: "/:pathMatch(.*)*", component: () => import("./pages/NotFound.vue") },
	],
});
