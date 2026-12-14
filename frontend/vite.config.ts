import { copyFileSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";
import tailwindcss from "@tailwindcss/vite";
import vue from "@vitejs/plugin-vue";
import { defineConfig, type Plugin } from "vite";

// The bench serves the built page at /edu/… (ie_edu/www/edu.html); its assets at /assets/ie_edu/frontend/.
const OUT = resolve(import.meta.dirname, "../ie_edu/public/frontend");
const PAGE = resolve(import.meta.dirname, "../ie_edu/www/edu.html");

function copyPage(): Plugin {
	return {
		name: "copy-page",
		apply: "build",
		closeBundle() {
			mkdirSync(resolve(PAGE, ".."), { recursive: true });
			copyFileSync(resolve(OUT, "index.html"), PAGE);
		},
	};
}

// In development the page is opened through Vite (http://localhost:8090/edu/…) and every Frappe path is
// proxied to the bench, so the browser sees one address and keeps its cookies.
const BENCH = process.env.BENCH_URL ?? "http://localhost:8000";
const SITE = process.env.FRAPPE_SITE ?? "ic2";
const proxy = { target: BENCH, headers: { "X-Frappe-Site-Name": SITE } };

export default defineConfig(({ command }) => ({
	base: command === "build" ? "/assets/ie_edu/frontend/" : "/",
	plugins: [vue(), tailwindcss(), copyPage()],
	resolve: { alias: { "@": resolve(import.meta.dirname, "src") } },
	build: { outDir: OUT, emptyOutDir: true },
	server: {
		port: 8090,
		proxy: { "/api": proxy, "/assets": proxy, "/files": proxy, "/private": proxy },
	},
}));
