// State and actions of the capstone evaluator sheet for one link: the server data (TanStack Query),
// current values, unsaved changes, checks, save and submit. The page and its components only display.
import {
	buildGrid,
	cellKey,
	checkValue,
	getSheet,
	missingCells,
	saveSheet,
	type Cell,
	type CellValue,
	type Grid,
	type Part,
	type Row,
	type Sheet,
} from "@/lib/capstone";
import { t } from "@/lib/i18n";
import { useQuery } from "@tanstack/vue-query";
import { computed, onBeforeUnmount, reactive, ref, watch } from "vue";

export type Mark = { kind: "error" | "missing"; message: string };
export type SheetPart = { part: Part; grid: Grid };
export type RoleSection = { role: string; sheets: Sheet[]; parts: SheetPart[] };

const ROLE_LABEL: Record<string, [string, string]> = {
	Advisor: ["อาจารย์ที่ปรึกษา", "Advisor"],
	"Departmental Committee": ["กรรมการภาควิชา", "Departmental committee"],
	"External Committee": ["กรรมการภายนอก", "External committee"],
	Student: ["ประเมินตนเองและเพื่อน", "Self and peer"],
};
export const roleLabel = (role: string) => t(...(ROLE_LABEL[role] ?? [role, role]));

export function useEvaluatorSheet(token: string) {
	const query = useQuery({ queryKey: ["capstone-sheet", token], queryFn: () => getSheet(token) });
	const data = query.data;

	const values = reactive(new Map<string, string | null>());
	const dirty = reactive(new Map<string, Map<string, CellValue>>()); // unsaved, per evaluation
	const status = reactive(new Map<string, Sheet["status"]>());
	const showMissing = reactive(new Set<string>());
	const problems = reactive(new Map<string, string>()); // server messages per evaluation
	const notice = ref<string | null>(null);
	const busy = ref(false);

	watch(
		data,
		(d) => {
			if (!d) return;
			values.clear();
			status.clear();
			for (const s of d.sheets) {
				status.set(s.evaluation, s.status);
				for (const c of s.cells) values.set(cellKey(s.evaluation, c), c.value);
			}
		},
		{ immediate: true },
	);

	/** One section per role the person holds, each with its own columns. */
	const sections = computed<RoleSection[]>(() => {
		const d = data.value;
		if (!d) return [];
		return [...new Set(d.sheets.map((s) => s.role))].map((role) => {
			const sheets = d.sheets.filter((s) => s.role === role);
			// IE-Project on top, TABEE below; a part with no columns is left out
			const parts = (["ie", "tabee"] as Part[])
				.map((part) => ({ part, grid: buildGrid({ ...d, sheets }, part) }))
				.filter((p) => p.grid.columns.length);
			return { role, sheets, parts };
		});
	});

	function rowOf(cell: Cell): Row | undefined {
		for (const sec of sections.value)
			for (const p of sec.parts) {
				const row = p.grid.rows.find((r) => r.cells.includes(cell));
				if (row) return row;
			}
	}
	const valueIn = (sheet: Sheet, cell: Cell) => values.get(cellKey(sheet.evaluation, cell)) ?? null;
	const cellValue = (cell: Cell) => {
		const row = rowOf(cell);
		return row ? valueIn(row.sheet, cell) : null;
	};

	const isLocked = (s: Sheet) => status.get(s.evaluation) !== "Pending" || !s.round_open;
	const locked = computed(
		() => new Set((data.value?.sheets ?? []).filter(isLocked).map((s) => s.evaluation)),
	);

	const marks = computed(() => {
		const out = new Map<string, Mark>();
		const d = data.value;
		if (!d) return out;
		for (const s of d.sheets) {
			for (const c of s.cells) {
				const key = cellKey(s.evaluation, c);
				const problem = checkValue(c, values.get(key) ?? null, d.options);
				if (problem) out.set(key, { kind: "error", message: problem });
			}
			if (showMissing.has(s.evaluation))
				for (const c of missingCells(s, (cell) => valueIn(s, cell)))
					out.set(cellKey(s.evaluation, c), { kind: "missing", message: t("ต้องกรอก", "Required") });
		}
		return out;
	});
	const errorsIn = (s: Sheet) =>
		s.cells.filter((c) => marks.value.get(cellKey(s.evaluation, c))?.kind === "error").length;
	const missingIn = (s: Sheet) => missingCells(s, (cell) => valueIn(s, cell)).length;

	function change(changes: { cell: Cell; value: string | null }[]) {
		for (const { cell, value } of changes) {
			const row = rowOf(cell);
			if (!row) continue;
			const evaluation = row.sheet.evaluation;
			const key = cellKey(evaluation, cell);
			values.set(key, value);
			if (!dirty.has(evaluation)) dirty.set(evaluation, new Map());
			dirty.get(evaluation)!.set(key, { student: cell.student, field: cell.field, value });
			problems.delete(evaluation);
		}
		notice.value = null;
	}

	const unsavedIn = (sheets: Sheet[]) => sheets.reduce((n, s) => n + (dirty.get(s.evaluation)?.size ?? 0), 0);
	const unsaved = computed(() => [...dirty.values()].reduce((n, m) => n + m.size, 0));

	async function saveOne(evaluation: string, submit = false) {
		// invalid cells stay unsaved (and red) so they do not block the rest
		const changed = dirty.get(evaluation) ?? new Map<string, CellValue>();
		const valid = [...changed].filter(([key]) => marks.value.get(key)?.kind !== "error");
		try {
			const result = await saveSheet(
				token,
				evaluation,
				valid.map(([, v]) => v),
				submit,
			);
			for (const [key] of valid) changed.delete(key);
			if (!changed.size) dirty.delete(evaluation);
			status.set(evaluation, result.status);
			problems.delete(evaluation);
			return true;
		} catch (e) {
			problems.set(evaluation, e instanceof Error ? e.message : String(e));
			return false;
		}
	}

	async function saveAll() {
		busy.value = true;
		notice.value = null;
		let ok = true;
		for (const evaluation of [...dirty.keys()]) ok = (await saveOne(evaluation)) && ok;
		busy.value = false;
		if (ok && unsaved.value)
			notice.value = t("บันทึกแล้ว ยกเว้นช่องสีแดงที่ไม่ถูกต้อง", "Saved, except the invalid (red) cells");
		else if (ok) notice.value = t("บันทึกแล้ว", "Saved");
	}

	/** Check a group before submitting: marks empty required cells; true when it can be submitted. */
	function readyToSubmit(s: Sheet) {
		notice.value = null;
		showMissing.add(s.evaluation);
		if (errorsIn(s) || missingIn(s)) {
			problems.set(
				s.evaluation,
				t(
					"ยังมีช่องที่ต้องแก้ไขหรือยังไม่ได้กรอก (ไฮไลต์ในตาราง)",
					"Some cells are invalid or still empty (highlighted in the sheet).",
				),
			);
			return false;
		}
		return true;
	}

	async function submit(s: Sheet) {
		busy.value = true;
		const ok = await saveOne(s.evaluation, true);
		busy.value = false;
		if (ok) notice.value = t(`ส่งผลประเมินกลุ่ม ${s.sections} แล้ว`, `Evaluation for ${s.sections} submitted`);
		return ok;
	}

	function warnUnsaved(e: BeforeUnloadEvent) {
		if (unsaved.value) e.preventDefault();
	}
	window.addEventListener("beforeunload", warnUnsaved);
	onBeforeUnmount(() => window.removeEventListener("beforeunload", warnUnsaved));

	return {
		query,
		data,
		sections,
		status,
		locked,
		marks,
		problems,
		notice,
		busy,
		unsaved,
		unsavedIn,
		cellValue,
		isLocked,
		missingIn,
		change,
		saveAll,
		readyToSubmit,
		submit,
	};
}
