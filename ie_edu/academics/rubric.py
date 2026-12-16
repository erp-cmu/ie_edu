"""CLO rubrics of the Capstone Plan: levels 0 to 4, each in Thai and English.

A level is filled when either language has text. The CLO's rubric is the generic one; a CLO Assessment
row may override it for one round (all levels, or none). A round keeps the rubric in effect when created.
"""

LEVELS = range(5)
FIELDS = [f"level_{i}_{lang}" for i in LEVELS for lang in ("th", "en")]


def _text(row, field) -> str:
	return (row.get(field) or "").strip()


def has_any(row) -> bool:
	return any(_text(row, f) for f in FIELDS)


def is_complete(row) -> bool:
	return all(_text(row, f"level_{i}_th") or _text(row, f"level_{i}_en") for i in LEVELS)


def values(row) -> dict:
	return {f: _text(row, f) or None for f in FIELDS}


def effective(assessment, clo):
	"""The row whose rubric applies: the assessment's override when it has one, else the CLO."""
	return assessment if has_any(assessment) else clo


def levels(row) -> list[dict]:
	"""[{level, th, en}] for the sheet."""
	return [
		{"level": i, "th": _text(row, f"level_{i}_th"), "en": _text(row, f"level_{i}_en")} for i in LEVELS
	]


def portfolio_text(row, level: int) -> str:
	"""One text per level for the course portfolio's rubric: Thai, then English, on separate lines."""
	return "\n".join(t for t in (_text(row, f"level_{level}_th"), _text(row, f"level_{level}_en")) if t)
