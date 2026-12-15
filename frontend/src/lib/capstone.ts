// Capstone evaluator sheet: API calls, and the pivot from the server's cells (one per student + field)
// to a grid (one row per group or student, one column per field).
import { call } from "./api";

export type CellKind = "pass_fail" | "letter" | "number" | "text" | "clo";

export type Cell = {
	student: string | null;
	field: string;
	clo_number: number | null;
	kind: CellKind;
	min: number | null;
	max: number | null;
	required: 0 | 1;
	student_name: string | null;
	hint: string | null;
	value: string | null;
};

export type Sheet = {
	evaluation: string;
	role: string;
	status: "Pending" | "Submitted";
	round: string;
	round_open: boolean;
	group: string;
	sections: string;
	project_title: string | null;
	members: Record<string, string>;
	cells: Cell[];
	submissions: { name: string; document_type: string; submitted_on: string | null }[];
	/** CLO statement and what is assessed, by CLO column */
	clos: Record<string, CloInfo>;
	/** CLO rubric in effect for this round, by CLO column (levels 0 to 4, Thai and English) */
	rubrics: Record<string, RubricLevel[]>;
	/** guideline text of IE-Project fields, by field */
	guidelines: Record<string, string>;
};

export type RubricLevel = { level: number; th: string; en: string };
export type CloInfo = { th: string | null; en: string | null; artifact: string | null };
/** One CLO column's reference: statement, artifact and rubric (from any sheet of the section that has it). */
export type CloRubric = { field: string; info: CloInfo | undefined; levels: RubricLevel[] | undefined };

export const cloRubrics = (sheets: Sheet[], fields: string[]): CloRubric[] =>
	fields.map((field) => ({
		field,
		info: sheets.map((s) => s.clos[field]).find(Boolean),
		levels: sheets.map((s) => s.rubrics[field]).find(Boolean),
	}));

export type SheetData = {
	evaluator: string | null;
	evaluator_id: string;
	evaluator_type: string;
	round_type: string;
	options: { letter: string[]; pass_fail: string[] };
	sheets: Sheet[];
};

export type CellValue = { student: string | null; field: string; value: string | null };

export const getSheet = (token: string) => call<SheetData>("ie_edu.capstone.sheet.get_sheet", { token });

export const saveSheet = (token: string, evaluation: string, values: CellValue[], submit = false) =>
	call<{ status: Sheet["status"]; missing: string[] }>(
		"ie_edu.capstone.sheet.save_sheet",
		{ token, evaluation, values, submit: submit ? 1 : 0 },
		{ post: true },
	);

export const submissionUrl = (token: string, submission: string) =>
	`/api/method/ie_edu.capstone.sheet.download_submission?${new URLSearchParams({ token, submission })}`;

export const cellKey = (evaluation: string, cell: Pick<Cell, "student" | "field">) =>
	`${evaluation}|${cell.student ?? ""}|${cell.field}`;

// ---- checks (the same rules as rounds.check_value on the server) ----

export function checkValue(cell: Cell, value: string | null, options: SheetData["options"]): string | null {
	if (value === null || value === "") return null;
	if (cell.kind === "pass_fail" && !options.pass_fail.includes(value)) return `${cell.field}: Pass / Fail`;
	if (cell.kind === "letter" && !options.letter.includes(value))
		return `${cell.field}: ${options.letter.join(", ")}`;
	if (cell.kind === "number" || cell.kind === "clo") {
		const n = Number(value);
		if (value.trim() === "" || Number.isNaN(n)) return `${cell.field}: enter a number`;
		if ((cell.min !== null && n < cell.min) || (cell.max !== null && n > cell.max))
			return `${cell.field}: ${cell.min ?? ""} to ${cell.max ?? ""}`;
	}
	return null;
}

// ---- grid ----

export type Column = { field: string; kind: CellKind; hint: string | null };

export type Row = {
	sheet: Sheet;
	student: string | null;
	label: string;
	isSelf: boolean;
	/** cells of this row by column index; a missing cell is not asked of this evaluator */
	cells: (Cell | undefined)[];
};

export type Grid = { columns: Column[]; rows: Row[] };

export type Part = "ie" | "tabee";

/** IE-Project cells (pass/fail, grades, numbers, comments) and TABEE cells (CLO levels) are shown apart. */
export const partOf = (cell: Cell): Part => (cell.kind === "clo" ? "tabee" : "ie");

export function buildGrid(data: SheetData, part?: Part): Grid {
	const cellsOf = (sheet: Sheet) => (part ? sheet.cells.filter((c) => partOf(c) === part) : sheet.cells);
	const columns: Column[] = [];
	const index = new Map<string, number>();
	for (const sheet of data.sheets) {
		for (const c of cellsOf(sheet)) {
			if (!index.has(c.field)) {
				index.set(c.field, columns.length);
				columns.push({ field: c.field, kind: c.kind, hint: c.hint });
			}
		}
	}
	const isStudent = data.evaluator_type === "Student";
	const rows: Row[] = [];
	for (const sheet of data.sheets) {
		const keys: (string | null)[] = [];
		for (const c of cellsOf(sheet)) if (!keys.includes(c.student)) keys.push(c.student);
		// a student sees their own row first, then their groupmates
		if (isStudent) keys.sort((a, b) => Number(b === data.evaluator_id) - Number(a === data.evaluator_id));
		for (const student of keys) {
			const cells: (Cell | undefined)[] = columns.map(() => undefined);
			for (const c of cellsOf(sheet)) if (c.student === student) cells[index.get(c.field)!] = c;
			rows.push({
				sheet,
				student,
				label: student ? `${student} ${sheet.members[student] ?? ""}`.trim() : "",
				isSelf: isStudent && student === data.evaluator_id,
				cells,
			});
		}
	}
	return { columns, rows };
}

/** Required cells still empty, given the current values. */
export function missingCells(sheet: Sheet, value: (cell: Cell) => string | null): Cell[] {
	return sheet.cells.filter((c) => c.required && !(value(c) ?? "").trim());
}
