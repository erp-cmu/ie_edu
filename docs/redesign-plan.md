# ie_edu redesign plan

As of 2026-12-12. Shared version: https://claude.ai/artifact/5yUJRhVwa4416YVrkWj5hs

## Goals and scope

The `ie_edu` app is rebuilt as one app with three modules: shared Academics data, TABEE quality tracking
for undergraduate curricula, and Capstone (merged from `ie_capstone_project`). The end result is PI
values per curriculum and academic year, computed from student-level CLO scores, so deficient areas show
up and student progress can be tracked.

- **In scope:** the three modules, new doctype names, validation, the scores-to-PI pipeline, reports, an
  indirect-assessment placeholder, and migration on ic2-dev then ic2-prod.
- **Out of scope for now:** master and PhD modules. They will be named after their QA method (for example
  Research QA, Industrial QA) once agreed with the department chair.
- **Data:** the existing data is exported to CSV and re-imported into the new doctypes. No rename patches.
- **ABET:** no longer used. Every ABET reference is removed.

## Modules and naming

Doctype names are unique across the whole site, so names carry their own meaning instead of the `EDU`
and `CAP` code prefixes. Shared doctypes use plain names; Frappe Education will not be installed, and no
installed app uses these names. QA-specific doctypes are prefixed with their framework (`TABEE`), so a
future framework gets its own prefix (for example `AUNQA`).

| Module    | Folder              | Holds                           | Name style                              |
| --------- | ------------------- | ------------------------------- | --------------------------------------- |
| Academics | `ie_edu/academics/` | Data shared by every curriculum | Plain: `Course`, `Student`              |
| TABEE     | `ie_edu/tabee/`     | Undergraduate quality tracking  | `TABEE PO`, `TABEE Course Portfolio`    |
| Capstone  | `ie_edu/capstone/`  | Capstone groups and evaluations | `Capstone Group`, `Capstone Evaluation` |

Desktop: the **TABEE** icon (renamed from IE Undergrad) opens a sidebar with Academics setup, TABEE and Capstone. The **IE Grad** desktop
icon and sidebar are removed; a future QA module gets its own icon, named after its framework. Staff use
one role, `EDU Manager`; faculty get a limited `Instructor` role (see Faculty forms).

## Doctypes and fields

Each old doctype maps to one new doctype; five are new. Child tables are prefixed with their parent's
name.

### Academics

| Doctype              | Replaces            | Key fields                                                                                      |
| -------------------- | ------------------- | ----------------------------------------------------------------------------------------------- |
| Curriculum           | EDU Curriculum      | name (EN), abbreviation, revision year (TH/EN), **degree_level** (Bachelor / Master / Doctoral) |
| Course               | EDU Course          | course number, abbreviation, name (TH/EN). No curriculum: a course serves several curricula.    |
| Student              | EDU Student         | student ID, names (TH/EN), curriculum                                                           |
| Section              | EDU Section         | section number                                                                                  |
| Section Link (child) | EDU Section Link    | section                                                                                         |
| Academic Year        | EDU Evaluation Year | year (TH/EN)                                                                                    |
| Grading Scale        | EDU Score Scaling   | name, method, min, max, thresholds 1–4                                                          |
| Assessment Tool      | EDU Assessment Tool | name                                                                                            |

### TABEE

| Doctype                                 | Replaces                  | Key fields                                                                                                                                                                  |
| --------------------------------------- | ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TABEE PO                                | EDU PO                    | curriculum, number, description (TH/EN)                                                                                                                                     |
| TABEE TK                                | EDU TK                    | curriculum, number, description (TH/EN)                                                                                                                                     |
| TABEE PI | EDU PI | curriculum, PO, TK (optional: PI 7 and PI 10 have none), number as text (for example `3.5 (1)`), description (TH/EN) |
| TABEE Course Portfolio (submittable)    | EDU Course CI             | course, curriculum, academic year, sections, discussion                                                                                                                     |
| ↳ TABEE Course Portfolio CLO            | EDU Course CI CLO         | CLO number, description (TH/EN)                                                                                                                                             |
| ↳ TABEE Course Portfolio PI Map         | EDU Course CI CLO PI Map  | CLO number, PI, CLO description (display only)                                                                                                                              |
| ↳ TABEE Course Portfolio Rubric         | EDU Course CI Rubric      | CLO number, level 0–4 descriptions                                                                                                                                          |
| ↳ TABEE Course Portfolio CLO Result     | EDU Course CI Eval        | CLO number, assessment tool, question, **source** (Manual / Score Collection), counts at levels 0–4, total, average, % at level 2 or above, discussion                      |
| ↳ TABEE Course Portfolio Evidence       | ABET and file slots       | type (raw scores / student work / other), CLO number, file, note                                                                                                            |
| TABEE Score Collection (submittable)    | EDU Eval Collection       | portfolio, CLO number, grading scale, source (Excel / Capstone)                                                                                                             |
| ↳ TABEE Score Collection Row            | EDU Eval Collection Table | student, section, raw score, score 0–4                                                                                                                                      |
| TABEE Survey Instrument                 | new                       | name, conducted by (Faculty / Department), scale min, scale max, run in system (yes / no)                                                                                   |
| ↳ TABEE Survey Instrument Question      | new                       | question (TH/EN), PI                                                                                                                                                        |
| TABEE Survey Invitation                 | new                       | instrument, curriculum, academic year, graduate, email, one-time token, sent on, expires on, responded on. The emailed link opens a public survey page with no login.       |
| TABEE Survey Response | new | instrument, curriculum, academic year, invitation, respondent (graduating student), submitted on. Used only by in-system instruments, first the Exit Survey. |
| ↳ TABEE Survey Response Answer          | new                       | question, score                                                                                                                                                             |
| TABEE Indirect Assessment (submittable) | new                       | curriculum, academic year, instrument, source (Manual for external surveys / In-system, aggregated from Survey Responses), respondents, evidence file                       |
| ↳ TABEE Indirect Assessment Item        | new                       | item text, PI, score on instrument scale, % meeting target (optional)                                                                                                       |
| TABEE Assessment Policy                 | new                       | curriculum, academic year, pass level, pass rate, default PI method, direct weight, indirect weight, survey conversion, minimum complexity criteria, complexity aggregation |
| TABEE Complexity Criterion              | new                       | number (1–7), description (TH/EN), mandatory (yes for criterion 1), active                                                                                                  |

### Capstone

| Doctype                           | Replaces         | Key fields                                                                                                                                                               |
| --------------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Capstone Group                    | CAP Group        | curriculum, academic year, advisor, co-advisor                                                                                                                           |
| ↳ Capstone Group Member           | CAP Group Table  | student                                                                                                                                                                  |
| Capstone Evaluation               | CAP Eval         | curriculum, academic year, capstone course, CLO, evaluator, grading scale                                                                                                |
| ↳ Capstone Evaluation List        | CAP Eval List    | group                                                                                                                                                                    |
| ↳ Capstone Evaluation Score       | CAP Eval Score   | recipient (student or group), score                                                                                                                                      |
| Capstone Complexity Review        | CAP Eval Complex | curriculum, academic year, group (one project), project title, reviewer, reviewer role (advisor / departmental committee / external committee), criteria met (computed), this reviewer's result (computed) |
| ↳ Capstone Complexity Review Item | new              | criterion, meets (yes / no), justification, TK references (TK3, TK4, TK6, TK8 for criterion 1)                                                                           |

The portal page (`www/capstone`) and the APIs (`api/auth.py`, `api/eval.py`) move into the Capstone
module with updated method paths.

## Validation rules

All checks run on the server in `validate`, so they hold for forms, imports and APIs alike. Descriptions
shown beside CLO numbers are overwritten from the CLO table on every save; they are never a source of
truth.

| Doctype                        | Rule                                                                                                                                                                                                                                                                                                                                                                             |
| ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| TABEE PO, TK, PI               | Number unique per curriculum; curriculum is Bachelor level                                                                                                                                                                                                                                                                                                                       |
| TABEE PI | PO and TK (when set) belong to the same curriculum as the PI |
| TABEE Course Portfolio         | One per course + curriculum + academic year; curriculum is Bachelor level                                                                                                                                                                                                                                                                                                        |
| TABEE Course Portfolio         | A section appears in only one portfolio per course and academic year                                                                                                                                                                                                                                                                                                             |
| TABEE Course Portfolio         | CLO numbers unique; every CLO number in PI Map, Rubric, CLO Result and Evidence exists in the CLO table                                                                                                                                                                                                                                                                          |
| TABEE Course Portfolio         | Every mapped PI belongs to the portfolio's curriculum; no duplicate CLO–PI pair                                                                                                                                                                                                                                                                                                  |
| TABEE Course Portfolio         | On submit: every CLO has a PI mapping and a result                                                                                                                                                                                                                                                                                                                               |
| CLO Result (Manual)            | Counts are 0 or more; total = sum of counts                                                                                                                                                                                                                                                                                                                                      |
| CLO Result (Score Collection)  | Read-only; filled from the submitted Score Collection                                                                                                                                                                                                                                                                                                                            |
| TABEE Score Collection         | Portfolio exists; CLO number exists in it; one collection per portfolio + CLO                                                                                                                                                                                                                                                                                                    |
| TABEE Score Collection Row     | Score 0–4; no duplicate student; section is one of the portfolio's sections                                                                                                                                                                                                                                                                                                      |
| TABEE Score Collection Row     | Student's curriculum differs from the portfolio's → warning, not an error                                                                                                                                                                                                                                                                                                        |
| TABEE Indirect Assessment Item | PI belongs to the same curriculum; score within the instrument's scale                                                                                                                                                                                                                                                                                                           |
| Capstone Evaluation            | CLO exists in the capstone course's portfolio for that curriculum and year                                                                                                                                                                                                                                                                                                       |
| TABEE Assessment Policy        | One per curriculum + academic year; direct + indirect weights = 100%; pass level 0–4; pass rate 0–100%                                                                                                                                                                                                                                                                           |
| TABEE Survey Response          | Instrument runs in system; invitation token unused and not expired; one response per respondent per instrument and year; every answer within the instrument's scale                                                                                                                                                                                                              |
| Capstone Complexity Review | One per group + reviewer, once per academic year; reviewer is the group's advisor or a departmental committee member (external committee members only when the template includes them); one item per active criterion; justification required when an item is met. Each review passes when criterion 1 and at least 3 of criteria 2–7 are met (at least 4 in total). The project passes when more than half of its reviews pass, fails when more than half fail, and is **undecided** on an even split |

## Scores to PI pipeline

Every direct source ends as one result per CLO in a submitted course portfolio. PI values are never
stored; reports compute them from submitted portfolios and indirect assessments.

```mermaid
flowchart LR
    excel[Excel raw scores] --> sc[Score Collection<br/>0–4 per student per CLO]
    cap[Capstone evaluations] --> sc
    sc --> res[Portfolio CLO Result<br/>counts, average, % at 2+]
    docx[Instructor docx] -- manual counts --> res
    res --> pid[PI direct<br/>with fail flag]
    survey[Surveys] --> ia[Indirect Assessment<br/>item scores, own scale]
    pid --> pio[PI overall<br/>direct + indirect]
    ia --> pio
```

1. **Excel raw scores:** staff import raw scores into a Score Collection for one portfolio and CLO. The
   grading scale converts each raw score to a level 0–4.
2. **Capstone:** the Capstone module combines departmental committee, external committee, advisor and peer scores into one score per
   student per CLO, then creates or updates a Score Collection with source Capstone.
3. **Instructor docx:** staff type the counts at each level into a CLO Result row with source Manual.
   These rows count toward PI values but carry no student data. Manual entry can be switched off later.
4. **Submit:** submitting a Score Collection fills its CLO Result row (counts, average, % at level 2 or
   above). Cancelling it clears the row.
5. **Surveys:** the Exit Survey (graduating students) runs in the system: students get a one-time link by email and answer a TABEE Survey Response, and
   submitting the Indirect Assessment (source In-system) averages the answers per question. External
   surveys are entered by hand (source Manual). Both are on the instrument's own scale; reports convert
   them to 0–4.

Student progress comes from Score Collection rows: student × course × CLO × year, linked to PIs through
the portfolio's mapping.

## Reports and settings

Calculation methods live in report code, not in stored data, so a method can be added or changed
without re-entering anything. The analysis report shows every method; the executive report shows only
the default set in the year's Assessment Policy.

| Report                               | Filters                                                            | Shows                                                                                                                                                                                                                                              |
| ------------------------------------ | ------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLO Results                          | curriculum, academic year, course                                  | Per CLO: average level, % at level 2 or above, failed flag (below the year's pass rate), source                                                                                                                                                    |
| PI Analysis                          | curriculum, academic year, **method**, direct / indirect / overall | Per PI: value under the chosen method, contributing CLOs and courses, failed CLO count, mapping change from the previous year                                                                                                                      |
| PI Executive Summary                 | curriculum, academic year                                          | Per PI: default-method value, deficient flag, trend over past years                                                                                                                                                                                |
| Mapping Change                       | curriculum, academic year                                          | Per course portfolio: CLO–PI pairs added, removed and kept versus last year, stability %                                                                                                                                                           |
| Student Progress                     | curriculum, student                                                | Per student: CLO levels by course and year, rolled up by PI (Score Collection data only)                                                                                                                                                           |
| Complex Problem Check (print format) | curriculum, academic year | For inspectors, in the TABEE form layout: criteria 1–7 as rows, one column per project, each cell the number of reviewers marking it met (for example 2/3), then reviews passed and the project result (pass / fail / undecided); a detail page lists each reviewer's marks and justifications |

### Initial PI methods (direct)

- **Pooled:** all student results from all mapped CLOs combined; larger classes weigh more. Manual rows
  add their counts.
- **Average of CLOs:** each mapped CLO counts equally.
- **Weakest CLO:** the lowest mapped CLO result.

Each method gives both an average level and a % at or above the pass level. The failed flag applies to
direct assessment only.

### Assessment policy per year

Settings live in a **TABEE Assessment Policy** per curriculum and academic year, like the CLO–PI mapping,
so a year can try new values without changing past results. A new year starts as a copy of the previous
year's policy. Reports read the policy of the year they show and stop with a message when none exists.

| Setting                     | Initial value                                                                 |
| --------------------------- | ----------------------------------------------------------------------------- |
| Pass level                  | 2                                                                             |
| Pass rate                   | 70%                                                                           |
| Default PI method           | Pooled                                                                        |
| Direct / indirect weight    | 70% / 30%                                                                     |
| Survey conversion           | Linear to 0–4                                                                 |
| Minimum complexity criteria | 4, including criterion 1                                                      |
| Complexity aggregation | Majority of reviews: each review passes or fails on its own (criterion 1 + 3 of 2–7); the project passes when more than half of its reviews pass, fails when more than half fail, undecided on an even split |

## Exit Survey

The graduate survey is called the **Exit Survey**. It is the TABEE Survey Instrument used as the first
indirect source for every PI (column "Indirect 1" in `tabee_pi_design_2026-12.xlsx`, sheet "PI V3").

- **One question per PI** (27 PIs in the current design), so each answer maps to exactly one PI.
- **Scale 0–4**, the same as direct assessment, so no conversion is needed.
- **Respondents:** graduating students of the curriculum, with email from the registrar student list.
- **Link:** sent by email, one-time, valid 14 days. Students usually answer during an on-site session so
  every student responds; the emailed link is still used.
- **Result per PI:** average score and % at 2 or above, entered into the Indirect Assessment (source
  In-system) on submit.
- **Respondents are recorded** to track who has not answered; reports show only totals per PI.
- **Wording:** each question is the PI description reworded as a self-rating ("I can …"); to be revisited.
- The **Employer Survey** ("Indirect 2", 12 PIs in the current design) is the university's and is
  being revised, so its PI mapping may change. For now staff enter, per PI, only the average response
  score as a decimal 0–4 (source Manual); no question-level data. The mapping is kept per academic year
  in the Indirect Assessment, so a revised form does not affect past years.

The PI design also lists two direct courses per PI ("Direct 1", "Direct 2"), which is the committee's
course assignment. "Project" (capstone) covers 14 of the 27 PIs.

## Migration steps

The work is done and verified on ic2-dev first; ic2-prod repeats the same scripted steps. ic2-dev is a
clone of ic2-prod, so the export scripts are tested on real data.

1. **Back up** both sites (`bench backup --with-files`) before any change.
2. **Export** every EDU and CAP doctype with data to CSV, with a script that also writes the column
   mapping to the new field names. Attachments are exported as files.
3. **Build** the new modules and doctypes in `ie_edu` on a branch. Move the capstone code, portal page
   and APIs into the Capstone module and update method paths.
4. **Remove ABET leftovers** and the attachment file-moving code (see `docs/known-issues.md`); grep the
   app for `abet`.
5. **Retire the old doctypes** with a patch that deletes the EDU and CAP doctypes and drops their
   tables, plus the orphan tables `tabEDU SO`, `tabEDU Course CI CSO` and `tabEDU Course CI CSO SO Map`.
6. **Retire `ie_capstone_project` safely:** its doctypes are deleted by the patch first, then the app is
   removed from the site and bench. Running `uninstall-app` while it still owns doctypes would delete
   them along with their data.
7. **Import** the CSVs in dependency order: Academics, then TABEE outcomes (PO, TK, PI), then
   portfolios, then Score Collections, then Capstone. Re-attach evidence files.
8. **Verify** record counts against the export, open sample portfolios and capstone evaluations, and run
   each report.
9. **Repeat on ic2-prod** in a maintenance window, after the ic2-dev run is signed off.

| Order | Data in old doctype                                                                       | Goes to                |
| ----- | ----------------------------------------------------------------------------------------- | ---------------------- |
| 1     | EDU Curriculum, Course, Student, Section, Evaluation Year, Score Scaling, Assessment Tool | Academics doctypes     |
| 2     | EDU PO, TK, PI                                                                            | TABEE PO, TK, PI       |
| 3     | EDU Course CI and child tables                                                            | TABEE Course Portfolio |
| 4     | EDU Eval Collection                                                                       | TABEE Score Collection |
| 5     | CAP Group, Eval, Eval Complex and child tables                                            | Capstone doctypes      |

## Open questions

- [ ] Employer Survey: the university is revising the form, so its questions and PI mapping may change.
      Revisit the mapping when the new form is out.
- [ ] Master and PhD modules, after discussion with the department chair.

## Faculty forms

Design as of 2026-12-13; most points agreed, open questions at the end. Faculty fill two web forms
instead of two Word files; the system generates the university Word files and staff get CLOs and CLO results, with raw data, at once. The
example university forms are in `docs/course_portfolio/`:

- `TABEE_1_…docx`: **Course Syllabus** (แผนการสอน), before term.
- `TABEE_2_…docx`: **Course Assessment** (การประเมินผลสัมฤทธิ์ของกระบวนวิชา), after term.

### Who owns each field

The TABEE committee assigns which PIs each course must cover; faculty decide how to teach and assess
them. Every field has one owner: fields not owned by faculty show read-only in their form, and the server
rejects changes to them (Frappe `permlevel`: committee fields at level 1, writable only by `EDU Manager`).

| Data                                                                                                               | Owner           | Source / where it lives                                          |
| ------------------------------------------------------------------------------------------------------------------ | --------------- | ---------------------------------------------------------------- |
| Course code, name, credits, course type, teaching method, assessment type (A–F, S/U, P), prerequisite, description | Staff           | `Course` (Academics), filled once                                |
| Curriculum, semester, year                                                                                         | Staff           | the portfolio record                                             |
| PI assignment for the course (which PIs, one CLO slot each)                                                        | TABEE committee | portfolio, set before term (the yearly mapping)                  |
| PO list and descriptions; CLO → PO matrix (Part 4)                                                                 | System          | derived from PI → PO; never typed                                |
| Lecturers and course coordinator (who gets links, who confirms)                                                    | Staff           | portfolio lecturer table, one row marked coordinator             |
| Venues, sections                                                                                                   | Faculty         | Course Syllabus                                                  |
| Main and recommended references                                                                                    | Faculty         | Course Syllabus                                                  |
| Weekly schedule (week, topic, lecture hours, lab hours)                                                            | Faculty         | Course Syllabus child table                                      |
| CLO statements (TH/EN), exactly one CLO per assigned PI                                                            | Faculty         | portfolio CLO table; the PI is fixed by the committee            |
| Additional CLOs (no PI)                                                                                            | Faculty         | separate table; printed in the syllabus, never used in PI values |
| Assessment plan: tool, % of grade, CLO measured                                                                    | Faculty         | portfolio; prefilled from last year                              |
| Grading policy text                                                                                                | Faculty         | Course Syllabus                                                  |
| Rubric levels 0–4 per CLO                                                                                          | Faculty         | portfolio rubric                                                 |
| Item used per CLO (tool, question no.) and a short note on how levels 0–4 were set                                 | Faculty         | portfolio; free text, the system does not convert raw scores     |
| Student ID, section, level 0–4 per CLO, total score out of 100                                                     | Faculty paste   | results grid                                                     |
| CLO counts at 0–4, average, % at 2+, pass/fail                                                                     | System          | computed from the grid and the year's Assessment Policy          |
| Grade distribution per section, average grade, mean/SD/min/max of total                                            | System          | computed from the grid                                           |
| Grade floors (A ≥ 72, B+ ≥ 68, …)                                                                                  | Faculty         | Course Assessment; letter grade = total score against the floors |
| Discussion per CLO (required when below the pass rate); course discussion                                          | Faculty         | Course Assessment                                                |

### Workflow

1. **Committee assigns** PIs to each course for the year (copied from the previous year, then edited).
   This opens a portfolio per course offering and notifies the coordinator.
2. **Before term, faculty fill the syllabus**, prefilled from last year's version: CLO text, schedule,
   references, assessment plan, rubric, items and thresholds. Submit → staff have CLOs; download
   `TABEE_1` as Word.
3. **After term, faculty paste results** into a jspreadsheet grid:
   `Student ID | Section | CLO1 (0–4) | CLO2 (0–4) | … | Total (0–100) | Grade`. Faculty convert their own
   scores to levels 0–4; the system takes the levels as given. Grade fills from the total and the grade
   floors; faculty type W (or other non-letter grades) over it. The server checks: ID format, duplicates,
   levels are whole numbers 0–4, total 0–100. Each ID is matched to the Student list (see Student list
   below).
4. Submit → the server creates the Score Collections, fills CLO Results, grade distribution per section
   and statistics (mean, SD, min, max of total, excluding W). Faculty add the discussions and download
   `TABEE_2` as Word.
5. **Committee reviews** and approves, or sends back with a comment.

States: Assigned → Syllabus draft → Syllabus submitted → Results draft → Results submitted → Approved.
Only staff can reopen a submitted stage.

### Design choices

- **Semester:** portfolios are keyed by course + curriculum + academic year + semester (`IEL_69_1` =
  2569, semester 1).
- **Shared vs TABEE data:** university-form content (schedule, references, grading) goes in an Academics
  doctype `Course Syllabus` per course offering, reusable by Master/PhD; `TABEE Course Portfolio` links to
  it and holds PIs, CLOs, rubric, items and results. Faculty see one form.
- **Frappe Workflow** for the states above, instead of a single submit.
- **jspreadsheet CE** (MIT) for the grid; all validation on the server.
- **docxtpl** for Word output from the university templates with `{{ }}` and loop tags. Generated files
  avoid copy errors seen in the example (CLO2 labelled CLO1, repeated rubric text).
- **Frontend:** one Vue + frappe-ui app, same stack as the capstone frontend.
- **Word output:** close to the university layout; small formatting changes are fine.
- **No raw-score conversion for faculty:** Grading Scale and Excel raw-score import stay only where staff
  still need them (for example Capstone).

### Faculty access by temporary link

Faculty already have Frappe accounts but rarely log in. Staff (or the workflow) send a link per portfolio
and stage. Proposal:

- Not a built-in Frappe feature. Frappe's "login with email link" logs the user into the full site, is
  requested by the user from the login page and expires in minutes; signed URLs (`get_signed_params`) only
  allow GET. So the link is our own token and leads to our own frontend, not the Frappe desk.
- **TABEE Form Link** record: portfolio, stage (syllabus / results), faculty user, token (random, stored
  hashed), expires on, revoked, last used. One link per lecturer of the portfolio.
- The link opens the faculty page (for example `/tabee-form/<token>`) with no login. Guest-allowed APIs
  check the token on every call and only reach that one portfolio and stage. Changes are recorded as that
  lecturer, with a version history of the grid.
- Every lecturer of the portfolio can edit until the **course coordinator** confirms the stage; only the
  coordinator's link shows the Confirm button. After that the page is read-only and only staff can
  reopen.
- Default expiry 14 days; staff can extend, revoke or resend. Logged-in faculty use the same page without
  a token. Expiry reminders: later.

### Student list

The registrar export (`docs/course_portfolio/studentnow.xlsx`, git-ignored, about 1,190 students) lists
every IE department student: bachelor, master and doctoral, regular and special programs.

- **Import** only what is needed: ID, Thai and English name, major, level, group (regular / special),
  plan, year admitted, email. The file also holds citizen ID, birthday, mobile and school history; these
  are not imported.
- **Curriculum** is derived from major + level + group (+ year admitted for the curriculum revision) by a
  mapping table staff maintain.
- **Re-import** each term: new students added, existing ones updated, none deleted.
- **In the grid:** an ID not in the list is marked **non-IE**. Non-IE students count in the grade
  distribution and statistics (the registrar form covers everyone) but not in CLO results. An IE student
  of another curriculum is flagged (see Mixed curricula below).

### Decisions

- Faculty write CLO wording; exactly one CLO per committee-assigned PI; a CLO never covers several PIs.
- CLOs without a PI go in a separate **Additional CLO** table and never count toward PI values.
- Faculty paste levels 0–4 per CLO and a total score out of 100; the system does not convert raw scores.
  Letter grades come from the total and the faculty's grade floors.
- One paste per portfolio: shared courses usually have different instructors per curriculum.
- Faculty use a temporary link to our own frontend (not the Frappe desk); one link per lecturer.
- All lecturers of the portfolio can edit until the course coordinator confirms.
- Students come from the registrar export; IDs not in it are non-IE.
- Word output follows the university template; slight reformatting is fine.
- No link-expiry reminder for now (good later feature). Links expire after 14 days by default.
- Non-IE students count in grade distribution and statistics, not in CLO results.
- Faculty who log in use a limited `Instructor` role that sees only portfolios where they are a lecturer.
- Older faculty may keep sending Word files; staff enter those by hand (CLO Result source Manual).

### Open questions

- [ ] None open; capstone rounds continue below.

## Capstone rounds (draft)

Draft as of 2026-12-13, from `docs/capstone/design_prompt.md` and `docs/capstone/clo_scoring.md`.
Capstone runs in three rounds (Proposal, Progress, Final). Each round is evaluated twice: the IE-Project
way (pass/fail and letter grade) and the TABEE way (CLO scores 0–4). A failed round is repeated as a
re-round; only the passed attempt counts toward CLOs.

### Records

| Doctype                 | Holds                                                                                                                                                                                  |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Capstone Exam Session | round type, date, room, departmental committee, external committee, groups in the session |
| Capstone Round          | group, round type, attempt no., re-round of (failed round), advisor, departmental committee, external committee, evaluations (copied from the template), **decision** (pass / fail, decided on, note: entered by staff) |
| Capstone Round Template | curriculum, academic year, round type; one row per evaluation: kind (IE-Project / TABEE / Complexity), evaluator (departmental committee / external committee / advisor / peer), target (group / each student), fields |
| ↳ Template field        | label, type (pass/fail, letter grade, number with min–max, CLO 0–4, text), CLO (for CLO fields), required                                                                              |
| Capstone Evaluation     | round, evaluator, evaluator role, kind; generated from the round; one per evaluator per evaluation                                                                                     |
| Capstone External Evaluator | name, organization, email; for external committee members without a Frappe account |
| ↳ Evaluation entry      | target (group or student), field, value                                                                                                                                                |

Fields are fully configurable per template row: for example a comment field can be added to the
advisor's IE-Project evaluation. A round copies the template when created; staff can still adjust that
round.

### Initial template

Two committees evaluate capstone. The **departmental committee** (IE faculty) evaluates both TABEE and
IE-Project. The **external committee** (from industry) evaluates TABEE only, usually a subset of CLOs.
Either committee can be assigned to any round; in practice the external committee comes to the Final
round.

| Kind | Evaluator | Target | Fields |
| --- | --- | --- | --- |
| IE-Project | Departmental committee | group | pass/fail, letter grade, report score 0–5, comment |
| IE-Project | Advisor | group, optional grade per student | letter grade |
| TABEE | Departmental committee | group | 0–4 per CLO assessed in this round |
| TABEE | External committee | group | 0–4 for the CLOs chosen for them, comment |
| TABEE | Advisor | each student | 0–4 per CLO, short reason |
| TABEE | Peer | each groupmate (not self) | 0–4 per peer-evaluated CLO (one today: teamwork) |
| Complexity | Departmental committee and advisor; external committee optional (usually not) | group | Proposal round only; the 7 TABEE criteria (see Capstone Complexity Review) |

### Workflow

1. Staff create an exam session, add groups and the departmental and external committee members; the system creates a Capstone Round per group
   and its Capstone Evaluations.
2. Each evaluator gets **one link per round type and academic year**, covering all their assignments:
   a committee member (departmental or external) sees one row per group across their sessions; an advisor with two groups sees both
   groups, a row per student, grouped by group; a student sees a row per groupmate.
3. Evaluators fill a jspreadsheet grid (same component as the faculty forms). IE-Project and TABEE
   columns sit side by side so each evaluator fills one sheet.
4. Departmental committee members meet and agree; staff enter the round **decision**. The page shows each member's
   pass/fail and the majority as a suggestion.
5. A failed round gets a **Create re-round** action: a new round, attempt + 1, linked to the failed one,
   same evaluations. The failed round keeps its records but is excluded from CLO calculation.

### CLO score per student

For each CLO, in each passed round:

1. μ = mean of the group scores from every committee member who scored the CLO, departmental and
   external alike (an external member counts as one more committee member).
2. r_i = advisor weight × advisor score + peer weight × mean peer score (weights in the yearly TABEE
   Assessment Policy, first year 80% / 20%; peers excluded when the CLO has no peer evaluation).
3. s_i = μ + k · (r_i − mean r), as in `clo_scoring.md`.
4. No committee score for the CLO → s_i = r_i.
5. CLO marked **same for the whole group** → s_i = μ for every member.

A CLO assessed in several rounds = mean of its round scores. Scores stay decimal; the Score Collection
(source Capstone) stores the decimal for evidence. The portfolio uses the whole-number level floor(s_i)
for both the counts at 0–4 and the average, exactly like regular courses, so TABEE_2 reads the same for
every course. Rounding down also keeps "% at level 2 or above" equal to "% with s_i ≥ 2".

### Evaluator sheets

IE-Project and TABEE columns sit side by side, so each evaluator fills one sheet.

| Evaluator | Rows | Columns |
| --- | --- | --- |
| Departmental committee | one per group | Group, Project, Advisor, Pass/Fail, Grade, Report (0–5), Comment, one column per CLO (0–4) |
| External committee | one per group | Group, Project, one column per assigned CLO (0–4), Comment |
| Advisor | one per student, grouped by group | Group, Student, Grade (group default, can differ per student), one column per CLO (0–4), Reason |
| Student | one per groupmate | Groupmate, one column per peer-evaluated CLO (0–4) |

Columns come from the round's evaluations, so a template change adds or removes columns.

### Decisions

- Pass/fail per round by departmental committee majority; staff enter the decision after the committee agrees.
- Peers give one 0–4 score per peer-evaluated CLO per groupmate; no self-rating.
- Advisor / peer weights 80% / 20% in the first policy year.
- Capstone CLO results use whole-number levels (rounded down) for counts and average, same as regular
  courses.
- Evaluator sheet layouts as above.
- Departmental committee evaluates TABEE and IE-Project; external committee evaluates TABEE only, on a
  chosen subset of CLOs, and counts as committee members for those CLOs. Both can be assigned to any
  round.
- External committee in the Complexity Review: allowed by the template, usually not used.
- Complexity Review result: majority of reviews; an even split is undecided.

### Open questions

- [ ] None open.
