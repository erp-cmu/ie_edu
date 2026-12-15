<script setup lang="ts">
import ErrorAlert from "@/components/ErrorAlert.vue";
import { pick, t } from "@/lib/i18n";
import { answersSchema, getSurvey, submitSurvey, type OpenSurvey } from "@/lib/survey";
import { useMutation, useQuery } from "@tanstack/vue-query";
import { computed, nextTick, ref, watch } from "vue";

const props = defineProps<{ token: string }>();

const { data, error, isPending } = useQuery({
	queryKey: ["survey", props.token],
	queryFn: () => getSurvey(props.token),
});
const survey = computed<OpenSurvey | null>(() => (data.value && !data.value.answered ? data.value : null));

// Answers survive a reload: kept in this browser until the survey is submitted.
const draftKey = `ie_edu_survey_${props.token.slice(0, 16)}`;
const answers = ref<Record<string, number>>(JSON.parse(localStorage.getItem(draftKey) ?? "{}"));
watch(answers, (value) => localStorage.setItem(draftKey, JSON.stringify(value)), { deep: true });

const scale = computed(() => {
	const s = survey.value;
	return s ? Array.from({ length: s.scale_max - s.scale_min + 1 }, (_, i) => s.scale_min + i) : [];
});
const answeredCount = computed(
	() => survey.value?.questions.filter((q) => answers.value[q.no] !== undefined).length ?? 0,
);
const total = computed(() => survey.value?.questions.length ?? 0);

const showMissing = ref(false);
const missing = computed(() => {
	if (!survey.value) return new Set<number>();
	const result = answersSchema(survey.value).safeParse(answers.value);
	return new Set(result.success ? [] : result.error.issues.map((i) => Number(i.path[0])));
});

const confirmDialog = ref<HTMLDialogElement>();
const submit = useMutation({
	mutationFn: () => submitSurvey(props.token, answers.value),
	onSuccess: () => {
		localStorage.removeItem(draftKey);
		confirmDialog.value?.close();
		window.scrollTo({ top: 0 });
	},
	onError: () => confirmDialog.value?.close(),
});

async function review() {
	if (missing.value.size) {
		showMissing.value = true;
		await nextTick();
		document
			.getElementById(`q${Math.min(...missing.value)}`)
			?.scrollIntoView({ behavior: "smooth", block: "center" });
		return;
	}
	confirmDialog.value?.showModal();
}
</script>

<template>
	<div v-if="isPending" class="flex justify-center p-16">
		<span class="loading loading-lg loading-spinner" />
	</div>

	<ErrorAlert v-else-if="error" :error="error" />

	<div
		v-else-if="data?.answered || submit.isSuccess.value"
		role="alert"
		class="alert alert-soft alert-success"
	>
		<div>
			<h1 class="text-lg font-semibold">
				{{ t("ขอบคุณที่ตอบแบบสำรวจ", "Thank you for answering the survey") }}
			</h1>
			<p>
				{{
					t(
						"คำตอบของท่านถูกบันทึกแล้ว ปิดหน้านี้ได้",
						"Your answers have been recorded. You may close this page.",
					)
				}}
			</p>
		</div>
	</div>

	<div v-else-if="survey" class="space-y-4 pb-28">
		<div class="card bg-base-100 shadow-sm">
			<div class="card-body">
				<h1 class="card-title text-xl">
					{{ pick(survey.title_th, survey.title_en) || t("แบบสำรวจ", "Survey") }}
				</h1>
				<p class="text-sm text-base-content/70">
					{{ t("ปีการศึกษา", "Academic year") }} {{ survey.academic_year }}
					<template v-if="survey.student_name"> · {{ survey.student_name }}</template>
				</p>
				<p v-if="survey.intro" class="whitespace-pre-line">{{ survey.intro }}</p>
				<p class="text-sm">
					{{
						t(
							`ให้คะแนน ${survey.scale_min} (น้อยที่สุด) ถึง ${survey.scale_max} (มากที่สุด) ทุกข้อ ส่งได้ครั้งเดียว`,
							`Rate every statement from ${survey.scale_min} (lowest) to ${survey.scale_max} (highest). You can submit once.`,
						)
					}}
				</p>
			</div>
		</div>

		<ol class="space-y-3">
			<li
				v-for="q in survey.questions"
				:id="`q${q.no}`"
				:key="q.no"
				class="card bg-base-100 shadow-sm"
				:class="{ 'ring-2 ring-error': showMissing && missing.has(q.no) }"
			>
				<div class="card-body gap-3 p-4 sm:flex-row sm:items-center">
					<p class="flex-1">
						<span class="font-semibold">{{ q.no }}.</span>
						{{ pick(q.question_th, q.question_en) }}
					</p>
					<div class="join self-start sm:self-center" role="radiogroup" :aria-label="`${q.no}`">
						<input
							v-for="v in scale"
							:key="v"
							v-model.number="answers[q.no]"
							class="btn join-item w-11 btn-sm sm:btn-md"
							type="radio"
							:name="`q${q.no}`"
							:value="v"
							:aria-label="String(v)"
						/>
					</div>
				</div>
			</li>
		</ol>

		<ErrorAlert v-if="submit.error.value" :error="submit.error.value" />

		<div class="fixed inset-x-0 bottom-0 border-t border-base-300 bg-base-100/95 p-3 backdrop-blur">
			<div class="mx-auto flex max-w-5xl items-center gap-3">
				<progress class="progress flex-1 progress-primary" :value="answeredCount" :max="total" />
				<span class="text-sm tabular-nums">{{ answeredCount }}/{{ total }}</span>
				<button class="btn btn-primary" :disabled="submit.isPending.value" @click="review">
					{{ t("ส่งคำตอบ", "Submit") }}
				</button>
			</div>
			<p v-if="showMissing && missing.size" class="mx-auto mt-1 max-w-5xl text-sm text-error">
				{{ t(`ยังไม่ได้ตอบ ${missing.size} ข้อ`, `${missing.size} statements not answered yet`) }}
			</p>
		</div>

		<dialog ref="confirmDialog" class="modal">
			<div class="modal-box">
				<h3 class="text-lg font-semibold">{{ t("ยืนยันการส่งคำตอบ", "Submit your answers?") }}</h3>
				<p class="py-3">
					{{ t("ส่งแล้วจะแก้ไขคำตอบไม่ได้", "Answers cannot be changed after submitting.") }}
				</p>
				<div class="modal-action">
					<form method="dialog">
						<button class="btn">{{ t("กลับไปแก้ไข", "Go back") }}</button>
					</form>
					<button
						class="btn btn-primary"
						:disabled="submit.isPending.value"
						@click="submit.mutate()"
					>
						<span v-if="submit.isPending.value" class="loading loading-sm loading-spinner" />
						{{ t("ส่ง", "Submit") }}
					</button>
				</div>
			</div>
			<form method="dialog" class="modal-backdrop"><button>close</button></form>
		</dialog>
	</div>
</template>
