"""Capstone CLO score per student (see "CLO score per student" in the redesign plan).

For each CLO, in each round that counts for a student:
  μ   = mean of the group scores of every committee member (departmental and external) who scored it
  r_i = weighted mean of advisor score (mean of advisor and co-advisor), mean peer score and self score, using only the evaluators the
        round's CLO row ticks; missing parts are left out and the weights rescaled
  s_i = μ + k · (r_i - mean r) with one k ≤ 1 per group so every s_i stays within 0-4
  no committee score → s_i = r_i; CLO "same for whole group" → s_i = μ
A CLO assessed in several rounds is the mean of its round scores. The round that counts for a student is
the latest passed round of each type (a re-round replaces the failed one; a student who changed groups
uses their latest).

A round's members are fixed; a member change means cancelling the round and restarting it."""

import frappe
from frappe import _

from ie_edu.capstone.doctype.capstone_plan.capstone_plan import CAPSTONE_TOOL, ensure_capstone_tool, get_plan

DETAIL_NOTE = "See detailed assessment table"


def spread(mu: float, r: dict[str, float]) -> dict[str, float]:
	"""Final scores around μ with the advisor/peer spread, scaled down at the 0-4 boundary."""
	if not r:
		return {}
	mean_r = sum(r.values()) / len(r)
	a = {s: v - mean_r for s, v in r.items()}
	k = 1.0
	top, bottom = max(a.values()), min(a.values())
	if top > 0:
		k = min(k, (4 - mu) / top)
	if bottom < 0:
		k = min(k, mu / -bottom)
	k = max(k, 0.0)
	return {s: mu + k * a[s] for s in a}


def _entries(round_name: str) -> list[frappe._dict]:
	return frappe.db.sql(
		"""select e.evaluator_role, if(e.evaluator_role = 'Student', e.evaluator, null) as evaluator_student, x.student, x.clo_number, x.score
		from `tabCapstone Evaluation` e
		join `tabCapstone Evaluation Entry` x on x.parent = e.name and x.parenttype = 'Capstone Evaluation'
		where e.round = %s and e.status = 'Submitted' and x.clo_number is not null and x.score is not null""",
		round_name,
		as_dict=True,
	)


def round_scores(round_doc, weights: dict[str, float]) -> dict[int, dict[str, float]]:
	"""CLO number -> student -> score for one round, over its active members."""
	active = {m.student for m in round_doc.members}
	entries = [
		e
		for e in _entries(round_doc.name)
		if (e.evaluator_student is None or e.evaluator_student in active)
		and (e.student is None or e.student in active)
	]
	out = {}
	for c in round_doc.clo_rows:
		mine = [e for e in entries if e.clo_number == c.clo_number]
		committee = [
			e.score
			for e in mine
			if e.evaluator_role in ("Departmental Committee", "External Committee") and e.student is None
		]
		mu = sum(committee) / len(committee) if committee else None
		if c.same_for_group:
			if mu is not None:
				out[c.clo_number] = {s: mu for s in active}
			continue
		r = {}
		for s in active:
			parts = []
			if c.advisor:
				# advisor and co-advisor: their mean
				adv = [e.score for e in mine if e.evaluator_role == "Advisor" and e.student == s]
				if adv:
					parts.append((weights["advisor"], sum(adv) / len(adv)))
			if c.peer:
				peers = [
					e.score
					for e in mine
					if e.evaluator_role == "Student" and e.student == s and e.evaluator_student != s
				]
				if peers:
					parts.append((weights["peer"], sum(peers) / len(peers)))
			if c.self_rating:
				own = [
					e.score
					for e in mine
					if e.evaluator_role == "Student" and e.student == s and e.evaluator_student == s
				]
				if own:
					parts.append((weights["self"], own[0]))
			total = sum(w for w, _v in parts)
			if total:
				r[s] = sum(w * v for w, v in parts) / total
		if mu is None:
			if r:
				out[c.clo_number] = r
		elif r:
			scores = spread(mu, r)
			# members without individual scores get the group level
			out[c.clo_number] = {s: scores.get(s, mu) for s in active}
		else:
			out[c.clo_number] = {s: mu for s in active}
	return out


def run_groups(curriculum: str, academic_year: str, semester: str) -> list[str]:
	return frappe.get_all(
		"Capstone Group",
		{
			"curriculum": curriculum,
			"academic_year": academic_year,
			"semester": semester,
			"status": ["!=", "Withdrawn"],
		},
		pluck="name",
	)


def compute(curriculum: str, academic_year: str, semester: str) -> dict:
	"""Scores per student per CLO for one run, the students still pending, and the details."""
	plan = get_plan(curriculum, academic_year)
	weights = {
		"advisor": plan.advisor_weight or 0,
		"peer": plan.peer_weight or 0,
		"self": plan.self_weight or 0,
	}
	required_types = {a.round_type for a in plan.clo_assessments}
	groups = run_groups(curriculum, academic_year, semester)

	rounds = [
		frappe.get_doc("Capstone Round", name)
		for name in frappe.get_all("Capstone Round", {"group": ["in", groups or [""]]}, pluck="name")
	]
	sections, in_group, removed = {}, set(), set()
	for g in groups:
		for m in frappe.get_doc("Capstone Group", g).members:
			if m.status == "Removed":
				removed.add(m.student)
			else:
				in_group.add(m.student)
				sections[m.student] = m.section
	students = set(in_group)

	# latest passed round of each type per student (by decision date, then attempt)
	latest: dict[tuple[str, str], object] = {}
	for r in sorted(rounds, key=lambda r: (str(r.decided_on or ""), r.attempt)):
		if r.status != "Passed":
			continue
		for m in r.members:
			latest[(m.student, r.round_type)] = r
			students.add(m.student)
			sections.setdefault(m.student, m.section)

	# removed from their group and active in no other group of the run: left the course,
	# neither scored nor pending
	left = removed - in_group
	students -= left
	pending = sorted(s for s in students if any((s, t) not in latest for t in required_types))
	per_round = {r.name: round_scores(r, weights) for r in {r.name: r for r in latest.values()}.values()}

	scores: dict[int, dict[str, float]] = {}
	for s in students:
		if s in pending:
			continue
		for c in plan.clos:
			values = []
			for t in required_types:
				r = latest[(s, t)]
				value = per_round[r.name].get(c.clo_number, {}).get(s)
				if value is not None:
					values.append(value)
			if values:
				scores.setdefault(c.clo_number, {})[s] = sum(values) / len(values)
	return {"scores": scores, "pending": pending, "left": sorted(left), "sections": sections, "plan": plan}


def portfolio_is_capstone(portfolio) -> bool:
	plan = get_plan(portfolio.curriculum, portfolio.academic_year, required=False)
	return bool(plan and plan.course == portfolio.course)


def pending_students(portfolio) -> list[str]:
	return compute(portfolio.curriculum, portfolio.academic_year, portfolio.semester)["pending"]


def write_score_collections(portfolio_name: str) -> dict:
	"""Create or replace the Score Collection (source Capstone) of every CLO of the portfolio, and point
	each CLO result at Capstone Tools. Raw score = decimal s_i; level = s_i (counts use its floor)."""
	p = frappe.get_doc("TABEE Course Portfolio", portfolio_name)
	if not portfolio_is_capstone(p):
		frappe.throw(_("{0} is not the capstone course of its Capstone Plan.").format(p.name))
	if p.status != "Results Draft":
		frappe.throw(_("Capstone scores are computed in Results Draft."))
	result = compute(p.curriculum, p.academic_year, p.semester)
	ensure_capstone_tool()
	written = 0
	for clo in p.clos:
		rows = [
			{
				"student": s,
				"section": result["sections"].get(s),
				"raw_score": round(v, 4),
				"level": round(min(max(v, 0), 4), 4),
			}
			for s, v in sorted(result["scores"].get(clo.clo_number, {}).items())
		]
		existing = frappe.db.get_value(
			"TABEE Score Collection",
			{"portfolio": p.name, "clo_number": clo.clo_number, "docstatus": ["<", 2]},
			["name", "docstatus"],
			as_dict=True,
		)
		if existing and existing.docstatus == 1:
			old = frappe.get_doc("TABEE Score Collection", existing.name)
			old.cancel()
			doc = frappe.copy_doc(old)
			doc.amended_from = old.name
		elif existing:
			doc = frappe.get_doc("TABEE Score Collection", existing.name)
		else:
			doc = frappe.new_doc("TABEE Score Collection")
			doc.portfolio, doc.clo_number = p.name, clo.clo_number
		doc.source, doc.grading_scale = "Capstone", None
		doc.set("rows", rows)
		doc.save()
		if rows:
			doc.submit()
			written += 1
	p.reload()
	for r in p.clo_results:
		r.assessment_tool, r.assessment_item = CAPSTONE_TOOL, DETAIL_NOTE
	p.flags.system_update = True
	p.save(ignore_permissions=True)
	return {"collections": written, "pending": result["pending"]}
