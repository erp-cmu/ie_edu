<script setup lang="ts">
// A jspreadsheet grid for the evaluator sheet. The grid only edits values: rows, columns and which cells
// may be edited come from the Grid model. Changes are reported to the page, which keeps the values.
import { cellKey, type Cell, type Grid, type SheetData } from "@/lib/capstone";
import { t } from "@/lib/i18n";
import jspreadsheet from "jspreadsheet-ce";
import "jspreadsheet-ce/dist/jspreadsheet.css";
import "jsuites/dist/jsuites.css";
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

const props = defineProps<{
	grid: Grid;
	options: SheetData["options"];
	/** evaluations whose cells cannot change (submitted, or the round has a decision) */
	locked: Set<string>;
	/** problems by cell key; `missing` marks required cells still empty */
	marks: Map<string, { kind: "error" | "missing"; message: string }>;
	value: (cell: Cell) => string | null;
}>();
const emit = defineEmits<{
	change: [changes: { cell: Cell; value: string | null }[]];
	/** the field of the selected column (null for the group and student columns) */
	select: [field: string | null];
	/** a CLO column header was clicked */
	header: [field: string];
}>();

const el = ref<HTMLDivElement>();
let sheet: jspreadsheet.WorksheetInstance | null = null;
const FIXED = 2; // group and student columns
const ROW_HEIGHT = 34;

const FILLER = 6;

// Blank read-only rows below the data leave room for drop-down lists (as a spreadsheet shows more rows
// than it uses). The grid is as tall as its rows, at most most of the window, and scrolls inside.
const height = (rows: number) =>
	Math.min(Math.max(240, (rows + FILLER) * ROW_HEIGHT + 40), Math.max(400, window.innerHeight - 190));

function build() {
	if (!el.value) return;
	jspreadsheet.destroy(el.value as jspreadsheet.JspreadsheetInstanceElement);
	const { columns, rows } = props.grid;
	const anyStudent = rows.some((r) => r.student);
	const data = rows.map((row, i) => {
		const first = i === 0 || rows[i - 1].sheet !== row.sheet;
		const group = first ? [row.sheet.sections, row.sheet.project_title].filter(Boolean).join(" ") : "";
		const who = row.isSelf
			? `${row.label} (${t("ตนเอง", "self")})`
			: row.student
				? row.label
				: anyStudent
					? t("ทั้งกลุ่ม", "Whole group")
					: "";
		return [group, who, ...row.cells.map((c) => (c ? (props.value(c) ?? "") : ""))];
	});
	const filler = FILLER;
	for (let i = 0; i < filler; i++) data.push(Array(FIXED + columns.length).fill(""));
	const mergeCells: Record<string, [number, number]> = {};
	rows.forEach((row, i) => {
		if (i > 0 && rows[i - 1].sheet === row.sheet) return;
		const span = rows.filter((r) => r.sheet === row.sheet).length;
		if (span > 1) mergeCells[jspreadsheet.helpers.getCellNameFromCoords(0, i)] = [1, span];
	});
	const instances = jspreadsheet(el.value, {
		parseFormulas: false, // values are data, never formulas
		toolbar: false,
		tabs: false,
		contextMenu: () => null,
		onselection: (_instance, x) => emit("select", props.grid.columns[x - FIXED]?.field ?? null),
		onafterchanges: (_instance, changes) => {
			const out: { cell: Cell; value: string | null }[] = [];
			for (const ch of changes) {
				const cell = props.grid.rows[Number(ch.y)]?.cells[Number(ch.x) - FIXED];
				if (!cell) continue;
				const v = ch.value === null || ch.value === undefined ? "" : String(ch.value).trim();
				out.push({ cell, value: v === "" ? null : v });
			}
			if (out.length) emit("change", out);
		},
		worksheets: [
			{
				data,
				mergeCells,
				tableOverflow: true,
				tableHeight: `${height(rows.length)}px`,
				tableWidth: "100%",
				freezeColumns: FIXED,
				allowInsertRow: false,
				allowManualInsertRow: false,
				allowInsertColumn: false,
				allowManualInsertColumn: false,
				allowDeleteRow: false,
				allowDeleteColumn: false,
				allowRenameColumn: false,
				columnSorting: false,
				columnDrag: false,
				rowDrag: false,
				allowComments: false,
				wordWrap: true,
				columns: [
					{ title: t("กลุ่ม", "Group"), type: "text", readOnly: true, width: 200, wordWrap: true },
					{
						title: anyStudent ? t("นักศึกษา", "Student") : " ",
						type: "text",
						readOnly: true,
						width: anyStudent ? 220 : 10,
					},
					...columns.map((c) => {
						const common = {
							title: c.field,
							width: c.kind === "text" ? 240 : 110,
							align: "center" as const,
						};
						if (c.kind === "pass_fail" || c.kind === "letter")
							return {
								...common,
								type: "dropdown" as const,
								source: [{ id: "", name: "—" }, ...props.options[c.kind]],
							};
						if (c.kind === "text")
							return {
								...common,
								type: "text" as const,
								wordWrap: true,
								align: "left" as const,
							};
						return { ...common, type: "text" as const };
					}),
				],
			},
		],
	});
	sheet = instances[0];
	// CLO headers open the CLO's definition and rubric
	el.value.querySelectorAll<HTMLTableCellElement>("thead td[data-x]").forEach((td) => {
		const column = columns[Number(td.dataset.x) - FIXED];
		if (column?.kind !== "clo") return;
		td.classList.add("clo-header");
		td.title = t("คลิกเพื่อดูเกณฑ์", "Click to see the rubric");
		td.addEventListener("click", () => emit("header", column.field));
	});
	for (let y = rows.length; y < data.length; y++)
		for (let x = 0; x < FIXED + columns.length; x++) {
			sheet.setReadOnly(jspreadsheet.helpers.getCellNameFromCoords(x, y), true);
			sheet.getCellFromCoords(x, y)?.classList.add("filler");
		}
	rows.forEach((row, y) => {
		const locked = props.locked.has(row.sheet.evaluation);
		row.cells.forEach((cell, i) => {
			const name = jspreadsheet.helpers.getCellNameFromCoords(i + FIXED, y);
			if (!cell || locked) sheet!.setReadOnly(name, true);
			if (!cell) sheet!.getCellFromCoords(i + FIXED, y).classList.add("not-asked");
		});
	});
	paint();
}

/** Show errors and empty required cells. */
function paint() {
	if (!sheet) return;
	props.grid.rows.forEach((row, y) => {
		row.cells.forEach((cell, i) => {
			const td = sheet!.getCellFromCoords(i + FIXED, y);
			if (!td) return;
			const mark = cell ? props.marks.get(cellKey(row.sheet.evaluation, cell)) : undefined;
			td.classList.toggle("cell-error", mark?.kind === "error");
			td.classList.toggle("cell-missing", mark?.kind === "missing");
			if (mark) td.title = mark.message;
			else td.removeAttribute("title");
		});
	});
}

onMounted(build);
watch(() => [props.grid, props.locked], build);
watch(() => props.marks, paint);
onBeforeUnmount(() => {
	if (el.value) jspreadsheet.destroy(el.value as jspreadsheet.JspreadsheetInstanceElement, true);
});
</script>

<template>
	<div class="sheet-grid"><div ref="el" /></div>
</template>

<style>
.sheet-grid .jss_worksheet {
	font-size: 15px;
}
.sheet-grid .jss_container,
.sheet-grid .jss_content {
	padding: 0;
}
.sheet-grid .jss_worksheet td.readonly {
	color: var(--color-base-content);
	background-color: var(--color-base-200);
}
.sheet-grid .jss_worksheet thead td.clo-header {
	cursor: pointer;
	color: var(--color-secondary);
	text-decoration: underline dotted;
	text-underline-offset: 3px;
}
.sheet-grid .jss_worksheet td.readonly.filler {
	background-color: transparent;
}
.sheet-grid .jss_worksheet td.not-asked {
	background-image: repeating-linear-gradient(45deg, transparent 0 6px, rgb(0 0 0 / 0.05) 6px 8px);
}
.sheet-grid .jss_worksheet td.cell-error {
	background-color: color-mix(in oklab, var(--color-error) 22%, white);
}
.sheet-grid .jss_worksheet td.cell-missing {
	box-shadow: inset 0 0 0 2px var(--color-warning);
}
</style>
