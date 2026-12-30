# Staging feedback (ic2-stage)

Issues found by staff and the lecturer while testing on `ic2-stage.iecmu.com` (2-week test period).
The plan is in `redesign-plan.md`, under "Staging (ic2-stage)". Keep names of students and their
scores out of this file: refer to records by their ID (portfolio, group, evaluation).

**Status:** Open, Fixed (deployed to staging, waiting for the reporter's check), Closed (checked),
Won't fix (with the reason).

## Deploys

| Date | Commit | What changed |
| ---- | ------ | ------------ |

## Issues

<!-- Copy this block for each issue. Number them in order: S-1, S-2, ... -->

### S-N: <short title>

- **Reported:** <date>, by <role: staff or lecturer>
- **Where:** <page or form>, <record ID>
- **Steps:** <what was done>
- **Expected / got:** <what should happen> / <what happened>
- **Status:** Open
- **Fix:** <commit, and a note>

### S-1: Course Portfolio instructor field can't list all faculty

- **Noted:** 2026-12-25
- **Where:** Course Portfolio, course instructor field
- **Got:** Faculty role can only add their own name. Staff role sees no faculty names at all.
- **Expected:** Both can pick any faculty member.
- **Cause:** Faculty records are limited to self, for profile update privacy. This field needs to
  override that restriction. EDU Manager also had no permission on IE Faculty in the app's files.
- **Status:** Open (fixed on ic2-dev 2026-12-29, not deployed yet)
- **Fix:** The Faculty field in the Lecturers table ignores user permissions (`ie_edu`), and EDU
  Manager gets `select` on IE Faculty (`ie_custom`): codes and names in link fields, not the
  profiles. Same change for the Capstone advisor, co-advisor and committee Member fields (Group,
  Round, Project Track); a group's advisor names are now filled on save. Deploy both apps: `git pull` in `ie_custom` too, then migrate.

### S-2: Allow "W" in the total score column

- **Noted:** 2026-12-25
- **Where:** Course Portfolio, full results page (faculty link), student results table
- **Got:** Entering "W" in "คะแนนรวม" is treated as an error and blocks submission.
- **Expected:** "W" is accepted in "คะแนนรวม", and the system fills "W" into "เกรด" automatically.
- **Status:** Open (fixed on ic2-dev 2026-12-29, not deployed yet)
- **Fix:** "W" (or "w") in the total is saved as no total and grade W; "เกรด" shows W after saving, like
  the other grades. A total of W with a different grade is refused. Deploy needs
  `bench build --app ie_edu`; no migrate.
- **Also fixed:** a student saved with no total and no grade got 0 and F at the next save or submit (a
  blank total is stored as 0). It now stays blank. A real 0 entered before the grade floors are set
  must be typed again once they are.

### S-3: Highlight missing required fields on save

- **Noted:** 2026-12-25
- **Where:** Course Portfolio, full results page (faculty link), e.g. the assessment tool
  ("เครื่องมือการประเมิน") and item ("ข้อ / งานที่มอบหมาย") fields under each CLO
- **Got:** After pressing save, it is hard to see which required fields are still empty.
- **Expected:** On save, empty required fields get a red border.
- **Status:** Open (fixed on ic2-dev 2026-12-30, not deployed yet)
- **Fix:** After Save is pressed, these get a red border until filled: the assessment tool, the item, the
  0-4 counts of a CLO with no result, and rubric levels with no text in either language. The
  discussion of a CLO below the pass rate already had one. Saving an incomplete form still works. The
  borders start again from the next save after a page reload. Results form only, not the syllabus.
  Deploy needs `bench build --app ie_edu`; no migrate.

### S-4: Show total students in the CLO table of the results Word document

- **Noted:** 2026-12-25
- **Where:** Course Portfolio, results Word document, Section 2 (CLO Evaluation) table
- **Got:** The table shows the number of students at each score (0-4), but no total.
- **Expected:** Add a total column: the sum of the 0-4 counts in each row. This is the number of
  students included in the TABEE score, not the total number of students in the class.
- **Status:** Open

### S-5: Missing symbol in the CLO table header of the results Word document

- **Noted:** 2026-12-25
- **Where:** Course Portfolio, results Word document, Section 2 (CLO Evaluation) table, last
  column header
- **Got:** An empty box shows in place of a symbol: "คะแนน □ 2" and "Scores □ 2".
- **Expected:** "คะแนน ≥ 2" and "Scores ≥ 2".
- **Cause:** Probably the font has no "≥" character (not checked).
- **Status:** Open

### S-6: Reword the "non-IE" warning in the results form

- **Noted:** 2026-12-25
- **Where:** Course Portfolio, full results page (faculty link), "ข้อควรตรวจสอบ (ส่งได้)" list
- **Got:** "6 students are non-IE or from another curri..." (cut off in the screenshot)
- **Expected:** "6 students are not in the program", not just "non-IE".
- **Status:** Open
