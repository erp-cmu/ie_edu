import { VueQueryPlugin } from "@tanstack/vue-query";
import { createApp } from "vue";
import App from "./App.vue";
import { queryClient } from "./lib/query";
import { router } from "./router";
import "./style.css";

createApp(App).use(router).use(VueQueryPlugin, { queryClient }).mount("#app");
