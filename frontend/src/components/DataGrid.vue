<script setup lang="ts">
// A plain jspreadsheet table for lists (schedule, assessment plan, grades, CLO levels). Rows are objects
// keyed by the column keys; trailing blank rows are dropped when reported, and the page drops the rest
// on save. Spare empty rows at the bottom take pasted data (paste from Excel works). Right-click
// inserts or deletes rows, except on fixed lists (spare = 0, such as the rubric). The grid is rebuilt
// only when `version` changes, so typing does not redraw it.
import { t } from "@/lib/i18n";
import jspreadsheet from "jspreadsheet-ce";
import "jspreadsheet-ce/dist/jspreadsheet.css";
import "jsuites/dist/jsuites.css";
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

export interface GridColumn {
	key: string;
	title: string;
	type?: "text" | "number" | "dropdown";
	source?: string[];
	width?: number;
	readOnly?: boolean;
	wrap?: boolean;
	align?: "left" | "center" | "right";
}
export type GridRow = Record<string, unknown>;
export type GridMark = { kind: "error" | "required" | "missing" | "info"; message: string };

const props = withDefaults(
	defineProps<{
		columns: GridColumn[];
		rows: GridRow[];
		version: number | string;
		readOnly?: boolean;
		/** empty rows kept at the bottom for new entries; 0 for a fixed list */
		spare?: number;
		/** marks by `${row}:${key}` */
		marks?: Map<string, GridMark>;
		maxHeight?: number;
	}>(),
	{ readOnly: false, spare: 5, marks: () => new Map(), maxHeight: 560 },
);
const emit = defineEmits<{ "update:rows": [rows: GridRow[]] }>();

const el = ref<HTMLDivElement>();
let sheet: jspreadsheet.WorksheetInstance | null = null;
const ROW_HEIGHT = 34;

function cellValue(col: GridColumn, raw: unknown): unknown {
	const text = raw === null || raw === undefined ? "" : String(raw).trim();
	if (text === "") return null;
	if (col.type === "number") {
		const n = Number(text.replace(/,/g, ""));
		return Number.isFinite(n) ? n : text; // a wrong value stays visible and is marked
	}
	return text;
}

const isBlank = (row: GridRow) => props.columns.every((c) => c.readOnly || row[c.key] === null);

function report() {
	if (!sheet) return;
	const data = sheet.getData() as unknown[][];
	const rows = data.map((line) =>
		Object.fromEntries(props.columns.map((c, i) => [c.key, cellValue(c, line[i])])),
	);
	// trailing blank rows are dropped; blank rows in between stay so marks keep their row numbers
	while (rows.length && isBlank(rows[rows.length - 1])) rows.pop();
	emit("update:rows", rows);
}

function build() {
	if (!el.value) return;
	jspreadsheet.destroy(el.value as jspreadsheet.JspreadsheetInstanceElement);
	const data = props.rows.map((r) => props.columns.map((c) => (r[c.key] ?? "") as string));
	const fixed = props.spare === 0;
	const spare = props.readOnly || fixed ? 0 : props.spare;
	for (let i = 0; i < spare; i++) data.push(props.columns.map(() => ""));
	if (!data.length) data.push(props.columns.map(() => ""));
	const height = Math.min(props.maxHeight, (data.length + 1) * ROW_HEIGHT + 24);
	const instances = jspreadsheet(el.value, {
		parseFormulas: false,
		toolbar: false,
		tabs: false,
		// right-click: insert or delete rows (none on fixed lists such as the rubric, none when read-only)
		contextMenu: (ws, _x, y) => {
			if (props.readOnly || fixed || y === null || y === undefined) return [];
			const row = Number(y);
			const selected = ws.getSelectedRows(true);
			const rows = selected.length && selected.includes(row) ? selected : [row];
			return [
				{
					title: t("แทรกแถวด้านบน", "Insert row above"),
					onclick: () => ws.insertRow(1, row, 1) /* insertBefore: typed as a number */,
				},
				{ title: t("แทรกแถวด้านล่าง", "Insert row below"), onclick: () => ws.insertRow(1, row, 0) },
				{ type: "line", title: "" },
				{
					title:
						rows.length > 1
							? t(`ลบ ${rows.length} แถวที่เลือก`, `Delete ${rows.length} selected rows`)
							: t("ลบแถวนี้", "Delete this row"),
					onclick: () => {
						// from the bottom up, so the row numbers still to delete do not move
						for (const r of [...rows].sort((a, b) => b - a)) ws.deleteRow(r, 1);
					},
				},
			];
		},
		onafterchanges: () => report(),
		oninsertrow: () => report(),
		ondeleterow: () => {
			report();
			paint();
		},
		worksheets: [
			{
				data,
				minSpareRows: spare,
				tableOverflow: true,
				tableHeight: `${height}px`,
				tableWidth: "100%",
				allowInsertRow: !props.readOnly && !fixed,
				allowManualInsertRow: !props.readOnly && !fixed,
				allowInsertColumn: false,
				allowManualInsertColumn: false,
				allowDeleteRow: !props.readOnly && !fixed,
				allowDeleteColumn: false,
				allowRenameColumn: false,
				columnSorting: false,
				columnDrag: false,
				rowDrag: false,
				allowComments: false,
				wordWrap: true,
				columns: props.columns.map((c) => ({
					title: c.title,
					width: c.width ?? 120,
					readOnly: props.readOnly || c.readOnly,
					wordWrap: c.wrap ?? c.type !== "number",
					align: c.align ?? (c.type === "number" ? "center" : "left"),
					...(c.type === "dropdown"
						? {
								type: "dropdown" as const,
								// a bare "" shows as "&nbsp;" in the list; label the empty choice as SheetGrid does
								source: [
									{ id: "", name: "—" },
									...(c.source ?? []).map((v) => ({ id: v, name: v })),
								],
							}
						: { type: "text" as const }),
				})),
			},
		],
	});
	sheet = instances[0];
	paint();
}

function paint() {
	if (!sheet) return;
	const rows = (sheet.getData() as unknown[][]).length;
	for (let y = 0; y < rows; y++)
		props.columns.forEach((c, x) => {
			const td = sheet!.getCellFromCoords(x, y);
			if (!td) return;
			const mark = props.marks.get(`${y}:${c.key}`);
			td.classList.toggle("cell-error", mark?.kind === "error");
			td.classList.toggle("cell-required", mark?.kind === "required");
			td.classList.toggle("cell-missing", mark?.kind === "missing");
			td.classList.toggle("cell-info", mark?.kind === "info");
			if (mark) td.title = mark.message;
			else td.removeAttribute("title");
		});
}

onMounted(build);
watch(() => [props.version, props.readOnly, props.columns.length], build);
watch(() => props.marks, paint);
onBeforeUnmount(() => {
	if (el.value) jspreadsheet.destroy(el.value as jspreadsheet.JspreadsheetInstanceElement, true);
});
</script>

<template>
	<div class="data-grid"><div ref="el" /></div>
</template>

<style>
.data-grid .jss_worksheet {
	font-size: 15px;
}
.data-grid .jss_container,
.data-grid .jss_content {
	padding: 0;
}
.data-grid .jss_worksheet td.readonly {
	color: var(--color-base-content);
	background-color: var(--color-base-200);
}
.data-grid .jss_worksheet td.cell-error {
	background-color: color-mix(in oklab, var(--color-error) 22%, white);
}
.data-grid .jss_worksheet td.cell-required {
	box-shadow: inset 0 0 0 2px var(--color-error);
}
.data-grid .jss_worksheet td.cell-missing {
	box-shadow: inset 0 0 0 2px var(--color-warning);
}
.data-grid .jss_worksheet td.cell-info {
	background-color: color-mix(in oklab, var(--color-info) 12%, white);
}
</style>
