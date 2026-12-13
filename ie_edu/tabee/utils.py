"""Shared helpers for the TABEE module."""

import math
import re

import frappe
from frappe import _

MANAGER_ROLES = ("EDU Manager", "System Manager")


def is_manager(user: str | None = None) -> bool:
	user = user or frappe.session.user
	return user == "Administrator" or bool(set(MANAGER_ROLES) & set(frappe.get_roles(user)))


def validate_bachelor(curriculum: str | None) -> None:
	"""TABEE applies to bachelor curricula only."""
	if curriculum and frappe.db.get_value("Curriculum", curriculum, "degree_level") != "Bachelor":
		frappe.throw(_("TABEE applies to Bachelor curricula; {0} is not one.").format(curriculum))


def pi_sort_key(pi_name: str) -> tuple:
	"""Sort PIs by their number: 'X-PI 3.5 (2)' -> (3, 5, 2)."""
	number = (pi_name or "").rsplit("PI ", 1)[-1]
	return tuple(int(n) for n in re.findall(r"\d+", number)) or (math.inf,)


def get_policy(curriculum: str, academic_year: str, *, required: bool = True):
	name = frappe.db.exists(
		"TABEE Assessment Policy", {"curriculum": curriculum, "academic_year": academic_year}
	)
	if not name:
		if required:
			frappe.throw(
				_("Create the TABEE Assessment Policy for {0}, academic year {1}, first.").format(
					curriculum, academic_year
				)
			)
		return None
	return frappe.get_cached_doc("TABEE Assessment Policy", name)


def to_whole_level(level: float) -> int:
	"""Whole level 0-4, rounded down (2.99 -> 2), as used for counts and averages."""
	return max(0, min(4, math.floor(level + 1e-9)))


def summarize_counts(counts: list[int], pass_level: int, pass_rate: float) -> dict:
	"""Total, average of whole levels, % at pass level or above, and pass/fail."""
	total = sum(counts)
	if not total:
		return {"total": 0, "average": 0, "percent_pass": 0, "passed": 0}
	average = sum(level * n for level, n in enumerate(counts)) / total
	percent = 100 * sum(counts[pass_level:]) / total
	return {
		"total": total,
		"average": round(average, 4),
		"percent_pass": round(percent, 4),
		"passed": 1 if percent >= pass_rate else 0,
	}


def faculty_user(faculty: str) -> str | None:
	"""The User of an IE Faculty, through its Employee record."""
	employee = frappe.db.get_value("IE Faculty", faculty, "employee")
	return frappe.db.get_value("Employee", employee, "user_id") if employee else None


def faculty_name(faculty: str) -> str | None:
	return frappe.db.get_value("IE Faculty", faculty, "full_name_en") or frappe.db.get_value(
		"IE Faculty", faculty, "full_name_th"
	)


def lecturer_portfolios_query(user: str) -> str:
	return (
		"select parent from `tabTABEE Course Portfolio Lecturer` "
		f"where parenttype = 'TABEE Course Portfolio' and user = {frappe.db.escape(user)}"
	)


DEFAULT_PASS_LEVEL, DEFAULT_PASS_RATE = 2, 70


def pass_rules(curriculum: str, academic_year: str) -> tuple[int, float]:
	"""Pass level and rate: from the TABEE Assessment Policy for bachelor curricula (required); master and
	doctoral curricula have no policy and use the defaults (level 2, 70%)."""
	bachelor = frappe.db.get_value("Curriculum", curriculum, "degree_level") == "Bachelor"
	policy = get_policy(curriculum, academic_year, required=bachelor)
	if policy:
		return policy.pass_level, policy.pass_rate
	return DEFAULT_PASS_LEVEL, DEFAULT_PASS_RATE
