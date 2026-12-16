"""Final results of a course offering: grade floors, grades, grade distribution and statistics.

Plain functions shared by course portfolios (TABEE now, other programs later). Rows are objects or
dicts with `student`, `section`, `total`, `grade` and the CLO levels (`read_levels`); floors have `grade` and `min_total`. Anything
that may differ between programs (the grading type) is a parameter.
"""

import json
import math
import re
import statistics
from itertools import pairwise

import frappe
from frappe import _

LETTERS = ("A", "B+", "B", "C+", "C", "D+", "D", "F")
POINTS = {"A": 4.0, "B+": 3.5, "B": 3.0, "C+": 2.5, "C": 2.0, "D+": 1.5, "D": 1.0, "F": 0.0}
# grades with no score behind them: withdrawn, incomplete, visitor (audit)
NOT_GRADED = ("W", "I", "V")
STUDENT_ID = re.compile(r"\d{9}")


def _get(row, field):
	return row.get(field) if isinstance(row, dict) else getattr(row, field, None)


def grade_scale(grading_type: str | None) -> dict:
	"""Grades a course of this grading type uses: `earned` (from the total, best first; the last one is
	what a total below every floor gets), `floors` (the grades that need a floor) and `allowed`."""
	if grading_type == "S/U":
		earned = ("S", "U")
	elif grading_type == "P":
		earned = ("P", "F")
	else:
		earned = LETTERS
	return {"earned": earned, "floors": earned[:-1], "allowed": (*earned, *NOT_GRADED)}


def check_floors(floors, grading_type: str | None) -> list[str]:
	"""Every grade that needs a floor has one, between 0 and 100, and better grades need more."""
	scale = grade_scale(grading_type)
	problems, seen = [], {}
	for f in floors:
		grade = (_get(f, "grade") or "").strip().upper()
		if grade not in scale["floors"]:
			problems.append(
				_("{0} is not a grade with a floor (use {1})").format(
					grade or "-", ", ".join(scale["floors"])
				)
			)
			continue
		if grade in seen:
			problems.append(_("grade {0} has two floors").format(grade))
		value = _get(f, "min_total")
		if value is None or not 0 <= float(value) <= 100:
			problems.append(_("the floor of {0} must be 0 to 100").format(grade))
			continue
		seen[grade] = float(value)
	if problems:
		return problems
	missing = [g for g in scale["floors"] if g not in seen]
	if missing and seen:
		problems.append(_("no floor for {0}").format(", ".join(missing)))
	ordered = [g for g in scale["floors"] if g in seen]
	for better, worse in pairwise(ordered):
		if seen[better] <= seen[worse]:
			problems.append(
				_("the floor of {0} ({1}) must be above the floor of {2} ({3})").format(
					better, seen[better], worse, seen[worse]
				)
			)
	return problems


def grade_for(total, floors, grading_type: str | None) -> str | None:
	"""The grade a total earns: the best grade whose floor it reaches, else the lowest grade."""
	if total is None:
		return None
	scale = grade_scale(grading_type)
	by_grade = {(_get(f, "grade") or "").strip().upper(): float(_get(f, "min_total") or 0) for f in floors}
	for grade in scale["floors"]:
		if grade in by_grade and float(total) >= by_grade[grade]:
			return grade
	return scale["earned"][-1] if by_grade else None


def floor_text(floors, grading_type: str | None) -> list[tuple[str, str]]:
	"""[(grade, range)] as the university form prints them: "≥ 72", "68 – น้อยกว่า 72" (en dash), ...,
	"น้อยกว่า 33"."""
	scale = grade_scale(grading_type)
	by_grade = {(_get(f, "grade") or "").strip().upper(): float(_get(f, "min_total")) for f in floors}
	out, upper = [], None
	for grade in scale["floors"]:
		if grade not in by_grade:
			continue
		low = _num(by_grade[grade])
		out.append((grade, f"≥ {low}" if upper is None else f"{low} \u2013 น้อยกว่า {upper}"))
		upper = low
	if upper is not None:
		out.append((scale["earned"][-1], f"น้อยกว่า {upper}"))
	return out


def _num(value: float) -> str:
	return str(int(value)) if float(value).is_integer() else f"{value:g}"


def graded(rows) -> list:
	"""Rows that count in the statistics: a total and a grade other than W, I or V."""
	return [
		r for r in rows if _get(r, "total") is not None and (_get(r, "grade") or "").upper() not in NOT_GRADED
	]


def distribution(rows, grading_type: str | None) -> dict:
	"""Grade counts per section and overall, with the average grade (A to F only).

	{"grades": [...columns...], "sections": [{"section", "counts": {grade: n}, "total", "average"}],
	"overall": {...same keys...}}. I and V are columns only when used."""
	scale = grade_scale(grading_type)
	used = {(_get(r, "grade") or "").upper() for r in rows}
	columns = [*scale["earned"], "W", *[g for g in ("I", "V") if g in used]]

	def summarize(group, label):
		counts = {g: 0 for g in columns}
		for r in group:
			g = (_get(r, "grade") or "").upper()
			if g in counts:
				counts[g] += 1
		lettered = sum(n for g, n in counts.items() if g in POINTS)
		points = sum(POINTS[g] * n for g, n in counts.items() if g in POINTS)
		return {
			"section": label,
			"counts": counts,
			"total": sum(counts.values()),
			"average": round(points / lettered, 2) if lettered else None,
		}

	sections = {}
	for r in rows:
		sections.setdefault(str(_get(r, "section") or "-"), []).append(r)
	return {
		"grades": columns,
		"sections": [summarize(sections[s], s) for s in sorted(sections)],
		"overall": summarize(rows, "Total"),
	}


def stats(rows) -> dict:
	"""Number of students (without W, I, V), mean, sample SD, minimum and maximum of the total."""
	totals = [float(_get(r, "total")) for r in graded(rows)]
	if not totals:
		return {"count": 0, "mean": None, "sd": None, "min": None, "max": None}
	return {
		"count": len(totals),
		"mean": round(statistics.fmean(totals), 2),
		"sd": round(statistics.stdev(totals), 2) if len(totals) > 1 else 0.0,
		"min": round(min(totals), 2),
		"max": round(max(totals), 2),
	}


def is_finite(value) -> bool:
	try:
		return math.isfinite(float(value))
	except TypeError, ValueError:
		return False


def read_levels(value) -> dict:
	"""The CLO levels of a result row, keyed by CLO number. Stored as {"CLO1": 4, "CLO2": 3}; bare
	numbers ("1") are read too. A key that names no CLO number is kept as written, for the checks to
	report."""
	data = (frappe.parse_json(value) if isinstance(value, str) else value) if value else {}
	out = {}
	for key, level in (data or {}).items():
		m = re.fullmatch(r"(?:CLO)?\s*(\d+)", str(key).strip(), re.IGNORECASE)
		out[int(m.group(1)) if m else str(key)] = level
	return out


def write_levels(levels: dict) -> str | None:
	"""Store CLO levels keyed by CLO number as readable JSON, in CLO order: {"CLO1": 4, "CLO2": 3}.
	Keys that are not numbers are kept as written (after the CLOs), for the checks to report."""
	kept = {k: v for k, v in (levels or {}).items() if v not in (None, "")}
	if not kept:
		return None
	numbers = sorted(k for k in kept if isinstance(k, int))
	others = [k for k in kept if not isinstance(k, int)]
	return json.dumps(
		{**{f"CLO{n}": kept[n] for n in numbers}, **{str(k): kept[k] for k in others}}, ensure_ascii=False
	)
